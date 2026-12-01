"""FR-08: every escalation carries a hand-over packet so tier two does not start from a raw ticket (Daniel)."""
from __future__ import annotations

from src import prompts
from src.config import ESCALATION_SUMMARY_LLM
from src.llm import LLMClient, ProviderUnavailable

PACKET_FIELDS = ("summary", "customer_goal", "uncertainty", "suggested_next_step", "intent", "urgency",
                 "sources", "draft", "reasons", "summary_source")


def build_packet(ticket, cls, passages, reasons: list[str], draft=None, llm: LLMClient | None = None,
                 guardrails: dict | None = None) -> dict:
    sources = [{"doc_id": p.doc_id, "title": p.title, "score": p.score} for p in passages[:3]]
    packet = {
        "intent": {"value": cls.intent, "confidence": cls.intent_confidence, "alternatives": cls.alternatives} if cls else None,
        "urgency": {"value": cls.urgency, "confidence": cls.urgency_confidence,
                    "note": "urgency is weakly predictable from text (decisions D-04); treat as a hint"} if cls else None,
        "sources": sources,
        "draft": draft.answer if draft and draft.answer else None,
        "draft_for_agent_review_only": bool(draft and draft.answer),
        "reasons": reasons,
        "guardrail_findings": (guardrails or {}).get("findings") or {},
    }
    summary = None
    if llm is not None and ESCALATION_SUMMARY_LLM and ticket.valid:
        p = prompts.load("PR-02_escalation_summary.txt")
        cls_text = (f"intent={cls.intent} ({cls.intent_confidence:.2f}); urgency={cls.urgency}; "
                    f"alternatives={[a['intent'] for a in cls.alternatives]}") if cls else "not classified"
        try:
            res = llm.complete_json(p.system, p.render(
                classification=cls_text, reasons="; ".join(reasons),
                passages=", ".join(f"{s['doc_id']}: {s['title']}" for s in sources) or "none",
                ticket=ticket.text.replace("</ticket>", "</ ticket>")), p.label)
            d = res.data
            summary = {"summary": str(d.get("summary", ""))[:600], "customer_goal": str(d.get("customer_goal", "")),
                       "uncertainty": str(d.get("uncertainty", "")),
                       "suggested_next_step": str(d.get("suggested_next_step", "")),
                       "summary_source": f"{p.label} via {res.model}"}
        except ProviderUnavailable:
            summary = None
        except Exception:
            summary = None
    if not summary or not summary["summary"]:
        first = (ticket.subject + ". " if ticket.subject else "") + ticket.body
        summary = {
            "summary": (first[:300] + ("..." if len(first) > 300 else "")) or "(empty ticket)",
            "customer_goal": f"Help with {cls.intent.replace('_', ' ')}" if cls else "unknown",
            "uncertainty": "; ".join(reasons),
            "suggested_next_step": (f"Check {sources[0]['title']} ({sources[0]['doc_id']}) first" if sources
                                    else "No relevant help article was found; investigate directly"),
            "summary_source": "template (model not used or unavailable)",
        }
    packet.update(summary)
    return packet
