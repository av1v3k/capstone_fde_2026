"""One ticket end to end: ingest → classify → retrieve → route → generate → validate → final decision.

Every stage writes a decision-log row. Nothing raises out of process(): any unexpected failure escalates
the ticket with a context packet and the run continues (A11).
"""
from __future__ import annotations

import time
import traceback

from src.classify import Classifier
from src.config import INTENT_CONFIDENCE_FLOOR, auto_respond_enabled, review_mode
from src.escalate import build_packet
from src.generate import final_reply, generate
from src.guardrails import check_input, check_output
from src.ingest import Ticket
from src.llm import LLMClient, LLMOutputError, ProviderUnavailable
from src.logging_store import DecisionLog
from src.monitoring import observe
from src.retrieve import Retriever
from src.route import Decision, final_route, pre_route


class Pipeline:
    def __init__(self, classifier: Classifier | None = None, retriever: Retriever | None = None,
                 llm: LLMClient | None = None, log: DecisionLog | None = None):
        self.classifier = classifier or Classifier()
        self.retriever = retriever or Retriever()
        self.llm = llm if llm is not None else LLMClient()
        self.log = log

    def _log(self, *args, **kw):
        if self.log:
            self.log.record(*args, **kw)

    def process(self, ticket: Ticket) -> dict:
        start = time.perf_counter()
        tid, summary = ticket.ticket_id, ticket.text[:200]
        cls = draft = in_g = out_g = None
        passages, packet, reply, error, reply_ready_s = [], None, None, None, None
        try:
            self._log(tid, "ingest", "continue" if ticket.valid else "escalate",
                      "normalised" if ticket.valid else "; ".join(ticket.problems), input_summary=summary,
                      requirement_ids=["FR-01"])
            cls = self.classifier.predict(ticket)
            self._log(tid, "classification", "continue", "intent and urgency predicted", input_summary=summary,
                      model_name="minilm+logreg", model_version=cls.model_version, prediction=cls.intent,
                      confidence=cls.intent_confidence, alternatives=cls.alternatives,
                      threshold=INTENT_CONFIDENCE_FLOOR, requirement_ids=["FR-02", "FR-03"])
            passages = self.retriever.search(ticket.text) if ticket.valid else []
            self._log(tid, "retrieval", "continue", f"{len(passages)} article(s) above relevance threshold",
                      sources=[{"doc_id": p.doc_id, "score": p.score} for p in passages],
                      threshold=self.retriever.min_score, requirement_ids=["FR-04"])
            in_g = check_input(ticket)
            decision = pre_route(ticket, cls, passages, input_guardrails=in_g)
            self._log(tid, "routing", decision.action if decision.action != "auto_respond" else "continue",
                      decision.reason, prediction=f"p_auto={cls.p_auto}", confidence=cls.p_auto,
                      threshold=decision.threshold, guardrails=in_g.to_dict(), requirement_ids=["FR-05", "FR-07"])
            if decision.action == "auto_respond":
                try:
                    draft = generate(ticket, cls.intent, passages, self.llm)
                    self._log(tid, "generation", "continue", "unsure: " + draft.unsure_reason if draft.unsure else "draft produced",
                              model_name=draft.model, prediction=f"unsure={draft.unsure}",
                              sources=draft.citations, prompt_version=draft.prompt_version, requirement_ids=["FR-06"])
                    out_g = check_output(ticket, draft, passages, cls.intent_confidence, INTENT_CONFIDENCE_FLOOR)
                    decision = final_route(decision, cls, draft, out_g, passages)
                    self._log(tid, "validation", "block" if out_g.blocked else "continue",
                              "blocked: " + ", ".join(out_g.failed) if out_g.blocked else "all guardrails passed",
                              guardrails=out_g.to_dict(), requirement_ids=["FR-07"])
                except ProviderUnavailable as exc:
                    decision = Decision("escalate", [f"model provider unavailable, escalated with context ({exc})"],
                                        decision.threshold)
                except LLMOutputError as exc:
                    decision = Decision("escalate", [f"model reply could not be parsed ({exc})"], decision.threshold)
            # Checked again here: drafting takes seconds, and the switch may have been used meanwhile.
            if decision.action == "auto_respond" and not auto_respond_enabled():
                decision = Decision("escalate", ["automatic replies are switched off (kill switch)"], decision.threshold)
            if decision.action == "auto_respond" and review_mode() not in {"", "off", "false", "0", "no"}:
                decision = Decision("escalate", ["draft ready: waiting for a person to approve it"], decision.threshold)
            reply_ready_s = round(time.perf_counter() - start, 4)  # before the hand-over summary, which no customer waits for
            if decision.action == "auto_respond":
                reply = final_reply(draft, passages)
            else:
                packet = build_packet(ticket, cls, passages, decision.reasons, draft, self.llm,
                                      out_g.to_dict() if out_g else (in_g.to_dict() if in_g else None))
        except Exception as exc:  # A11: never stop the run because of one ticket
            error = traceback.format_exc(limit=3)
            decision = Decision("escalate", [f"internal error, escalated for safety: {type(exc).__name__}"])
            try:
                packet = build_packet(ticket, cls, passages, decision.reasons, None, None)
            except Exception:
                packet = {"summary": ticket.text[:300], "reasons": decision.reasons, "summary_source": "emergency"}
        try:
            self._log(tid, "final", decision.action, decision.reason, input_summary=summary,
                      model_name=draft.model if draft else None,
                      model_version=cls.model_version if cls else None,
                      prediction=cls.intent if cls else None, confidence=cls.intent_confidence if cls else None,
                      sources=[{"doc_id": p.doc_id, "score": p.score} for p in passages],
                      threshold=decision.threshold, guardrails=(out_g or in_g).to_dict() if (out_g or in_g) else None,
                      prompt_version=draft.prompt_version if draft else None,
                      requirement_ids=["FR-05", "FR-08", "FR-09"])
        except Exception:
            error = (error or "") + traceback.format_exc(limit=2)
        result = {
            "ticket_id": tid, "channel": ticket.channel, "customer_tier": ticket.customer_tier,
            "customer_region": ticket.customer_region, "language_fluency": ticket.language_fluency,
            "text_length": len(ticket.text), "received_at": ticket.received_at,
            "classification": cls.to_dict() if cls else None,
            "passages": [{"doc_id": p.doc_id, "chunk_id": p.chunk_id, "score": p.score} for p in passages],
            "decision": decision.to_dict(),
            "draft": draft.to_dict() if draft else None,
            "guardrails": {"input": in_g.to_dict() if in_g else None, "output": out_g.to_dict() if out_g else None},
            "reply": reply, "escalation_packet": packet,
            "latency_s": round(time.perf_counter() - start, 4), "reply_ready_s": reply_ready_s,
            "rate_limit_wait_s": draft.wait_s if draft else 0.0, "error": error, "labels": ticket.labels,
        }
        observe(result)
        return result
