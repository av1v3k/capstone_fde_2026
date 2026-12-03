"""One ticket end to end, run as a LangGraph graph (Project Brief section 09).

read_ticket -> classify -> retrieve -> check_input -> first_gate -+-> draft -> check_reply -> send_check -+-> reply -----+
                                                                  |                                       |              |
                                                                  +-----------------> hand_over <---------+              |
                                                                                          |                              |
                                                                                          +----------> record <----------+
Any step that fails goes to `safety`, which hands the ticket to a person, then `record`. Nothing raises out of
process(), so one bad ticket never stops a run (A11). Every stage writes a decision-log row.
"""
from __future__ import annotations

import time
import traceback
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph
from langsmith import tracing_context

from src.classify import Classifier
from src.config import INTENT_CONFIDENCE_FLOOR, auto_respond_enabled, review_mode
from src.escalate import build_packet
from src.generate import final_reply, generate
from src.guardrails import check_input, check_output, remember_name
from src.ingest import Ticket
from src.llm import LLMClient, LLMOutputError, ProviderUnavailable
from src.logging_store import DecisionLog
from src.monitoring import observe
from src.retrieve import Retriever
from src.route import Decision, final_route, pre_route


class TicketState(TypedDict, total=False):
    """What the steps share. Each step returns only the parts it changes."""

    ticket: Any
    started: float
    cls: Any
    passages: list
    input_checks: Any
    draft: Any
    output_checks: Any
    decision: Any
    reply: str | None
    packet: dict | None
    reply_ready_s: float | None
    error: str | None


class Pipeline:
    def __init__(self, classifier: Classifier | None = None, retriever: Retriever | None = None,
                 llm: LLMClient | None = None, log: DecisionLog | None = None):
        self.classifier = classifier or Classifier()
        self.retriever = retriever or Retriever()
        self.llm = llm if llm is not None else LLMClient()
        self.log = log
        self.graph = self._build()

    def _log(self, *args, **kw):
        if self.log:
            self.log.record(*args, **kw)

    # ---- the graph -------------------------------------------------------------------------------------------

    def _build(self):
        g = StateGraph(TicketState)
        for step in (self.read_ticket, self.classify, self.retrieve, self.check_input, self.first_gate,
                     self.draft, self.check_reply, self.send_check, self.reply, self.hand_over):
            g.add_node(step.__name__, self._safe(step))
        g.add_node("safety", self.safety)
        g.add_node("record", self.record)

        g.add_edge(START, "read_ticket")
        order = ["read_ticket", "classify", "retrieve", "check_input", "first_gate"]
        for a, b in zip(order, order[1:]):
            self._edge(g, a, lambda s, b=b: b, [b])
        self._edge(g, "first_gate", self._answer_or("draft"), ["draft", "hand_over"])
        self._edge(g, "draft", self._answer_or("check_reply"), ["check_reply", "hand_over"])
        self._edge(g, "check_reply", self._answer_or("send_check"), ["send_check", "hand_over"])
        self._edge(g, "send_check", self._answer_or("reply"), ["reply", "hand_over"])
        for last in ("reply", "hand_over"):
            self._edge(g, last, lambda s: "record", ["record"])
        g.add_edge("safety", "record")
        g.add_edge("record", END)
        return g.compile()

    @staticmethod
    def _edge(g, step: str, choose, targets: list[str]) -> None:
        g.add_conditional_edges(step, lambda s: "safety" if s.get("error") else choose(s), [*targets, "safety"])

    @staticmethod
    def _answer_or(next_step: str):
        return lambda s: next_step if s["decision"].action == "auto_respond" else "hand_over"

    @staticmethod
    def _safe(step):
        def run(state: TicketState) -> dict:
            try:
                return step(state)
            except Exception as exc:  # A11: keep what earlier steps found and send the ticket to a person
                return {"error": traceback.format_exc(limit=3), "reply": None, "decision": _internal_error(exc)}
        return run

    # ---- the steps -------------------------------------------------------------------------------------------

    def read_ticket(self, s: TicketState) -> dict:
        t = s["ticket"]
        remember_name(t.customer_name)
        self._log(t.ticket_id, "ingest", "continue" if t.valid else "escalate",
                  "normalised" if t.valid else "; ".join(t.problems), input_summary=t.text[:200],
                  requirement_ids=["FR-01"])
        return {"passages": []}

    def classify(self, s: TicketState) -> dict:
        t = s["ticket"]
        cls = self.classifier.predict(t)
        self._log(t.ticket_id, "classification", "continue", "intent and urgency predicted",
                  input_summary=t.text[:200], model_name="minilm+logreg", model_version=cls.model_version,
                  prediction=cls.intent, confidence=cls.intent_confidence, alternatives=cls.alternatives,
                  threshold=INTENT_CONFIDENCE_FLOOR, requirement_ids=["FR-02", "FR-03"])
        return {"cls": cls}

    def retrieve(self, s: TicketState) -> dict:
        t = s["ticket"]
        passages = self.retriever.search(t.text) if t.valid else []
        self._log(t.ticket_id, "retrieval", "continue", f"{len(passages)} article(s) above relevance threshold",
                  sources=_sources(passages), threshold=getattr(self.retriever, "min_score", None),
                  requirement_ids=["FR-04"])
        return {"passages": passages}

    def check_input(self, s: TicketState) -> dict:
        return {"input_checks": check_input(s["ticket"])}

    def first_gate(self, s: TicketState) -> dict:
        cls, checks = s["cls"], s["input_checks"]
        decision = pre_route(s["ticket"], cls, s["passages"], input_guardrails=checks)
        self._log(s["ticket"].ticket_id, "routing",
                  decision.action if decision.action != "auto_respond" else "continue", decision.reason,
                  prediction=f"p_auto={cls.p_auto}", confidence=cls.p_auto, threshold=decision.threshold,
                  guardrails=checks.to_dict(), requirement_ids=["FR-05", "FR-07"])
        return {"decision": decision}

    def draft(self, s: TicketState) -> dict:
        try:
            draft = generate(s["ticket"], s["cls"].intent, s["passages"], self.llm)
        except ProviderUnavailable as exc:
            return {"decision": Decision("escalate", [f"model provider unavailable, escalated with context ({exc})"],
                                         s["decision"].threshold)}
        except LLMOutputError as exc:
            return {"decision": Decision("escalate", [f"model reply could not be parsed ({exc})"], s["decision"].threshold)}
        self._log(s["ticket"].ticket_id, "generation", "continue",
                  "unsure: " + draft.unsure_reason if draft.unsure else "draft produced",
                  model_name=draft.model, prediction=f"unsure={draft.unsure}", sources=draft.citations,
                  prompt_version=draft.prompt_version, requirement_ids=["FR-06"])
        return {"draft": draft}

    def check_reply(self, s: TicketState) -> dict:
        checks = check_output(s["ticket"], s["draft"], s["passages"], s["cls"].intent_confidence, INTENT_CONFIDENCE_FLOOR)
        decision = final_route(s["decision"], s["cls"], s["draft"], checks, s["passages"])
        self._log(s["ticket"].ticket_id, "validation", "block" if checks.blocked else "continue",
                  "blocked: " + ", ".join(checks.failed) if checks.blocked else "all guardrails passed",
                  guardrails=checks.to_dict(), requirement_ids=["FR-07"])
        return {"output_checks": checks, "decision": decision}

    def send_check(self, s: TicketState) -> dict:
        # Checked again here: drafting takes seconds, and the switch may have been used meanwhile.
        threshold = s["decision"].threshold
        if not auto_respond_enabled():
            return {"decision": Decision("escalate", ["automatic replies are switched off (kill switch)"], threshold)}
        if review_mode() not in {"", "off", "false", "0", "no"}:
            return {"decision": Decision("escalate", ["draft ready: waiting for a person to approve it"], threshold)}
        return {"decision": s["decision"]}

    def reply(self, s: TicketState) -> dict:
        return {"reply_ready_s": _elapsed(s), "reply": final_reply(s["draft"], s["passages"])}

    def hand_over(self, s: TicketState) -> dict:
        ready = _elapsed(s)  # before the hand-over summary, which no customer waits for
        checks = s.get("output_checks") or s.get("input_checks")
        return {"reply_ready_s": ready,
                "packet": build_packet(s["ticket"], s.get("cls"), s["passages"], s["decision"].reasons, s.get("draft"),
                                       self.llm, checks.to_dict() if checks else None)}

    def safety(self, s: TicketState) -> dict:
        return {"packet": _safety_packet(s), "reply": None}

    def record(self, s: TicketState) -> dict:
        try:
            self._record(s)
        except Exception:
            return {"error": (s.get("error") or "") + traceback.format_exc(limit=2)}
        return {"decision": s["decision"]}

    def _record(self, s: TicketState) -> None:
        t, cls, draft, decision = s["ticket"], s.get("cls"), s.get("draft"), s["decision"]
        checks = s.get("output_checks") or s.get("input_checks")
        self._log(t.ticket_id, "final", decision.action, decision.reason, input_summary=t.text[:200],
                  model_name=draft.model if draft else None, model_version=cls.model_version if cls else None,
                  prediction=cls.intent if cls else None, confidence=cls.intent_confidence if cls else None,
                  sources=_sources(s.get("passages") or []), threshold=decision.threshold,
                  guardrails=checks.to_dict() if checks else None,
                  prompt_version=draft.prompt_version if draft else None,
                  requirement_ids=["FR-05", "FR-08", "FR-09"])

    # ---- the entry point -------------------------------------------------------------------------------------

    def process(self, ticket: Ticket) -> dict:
        state: TicketState = {"ticket": ticket, "started": time.perf_counter(), "passages": []}
        try:
            with tracing_context(enabled=False):  # customer text is never sent to LangSmith
                state = self.graph.invoke(state)
        except Exception as exc:  # the graph itself failed
            state.update(error=traceback.format_exc(limit=3), decision=_internal_error(exc), reply=None)
            state["packet"] = _safety_packet(state)
            state.update(self.record(state))
        result = _result(state)
        observe(result)
        return result


def _internal_error(exc: Exception) -> Decision:
    return Decision("escalate", [f"internal error, escalated for safety: {type(exc).__name__}"])


def _safety_packet(s: TicketState) -> dict:
    try:
        return build_packet(s["ticket"], s.get("cls"), s.get("passages") or [], s["decision"].reasons, None, None)
    except Exception:
        return {"summary": s["ticket"].text[:300], "reasons": s["decision"].reasons, "summary_source": "emergency"}


def _elapsed(s: TicketState) -> float:
    return round(time.perf_counter() - s["started"], 4)


def _sources(passages: list) -> list[dict]:
    return [{"doc_id": p.doc_id, "score": p.score} for p in passages]


def _result(s: TicketState) -> dict:
    t, cls, draft = s["ticket"], s.get("cls"), s.get("draft")
    in_g, out_g = s.get("input_checks"), s.get("output_checks")
    return {
        "ticket_id": t.ticket_id, "channel": t.channel, "customer_tier": t.customer_tier,
        "customer_region": t.customer_region, "language_fluency": t.language_fluency,
        "text_length": len(t.text), "received_at": t.received_at,
        "classification": cls.to_dict() if cls else None,
        "passages": [{"doc_id": p.doc_id, "chunk_id": p.chunk_id, "score": p.score} for p in s.get("passages") or []],
        "decision": s["decision"].to_dict(),
        "draft": draft.to_dict() if draft else None,
        "guardrails": {"input": in_g.to_dict() if in_g else None, "output": out_g.to_dict() if out_g else None},
        "reply": s.get("reply"), "escalation_packet": s.get("packet"),
        "latency_s": _elapsed(s), "reply_ready_s": s.get("reply_ready_s"),
        "rate_limit_wait_s": draft.wait_s if draft else 0.0, "error": s.get("error"), "labels": t.labels,
    }
