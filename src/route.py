"""FR-05 routing. Week 1 version: deterministic rules without generation or guardrails.

Auto-respond only if every condition holds; otherwise escalate with the reasons listed.
Week 2 adds generation, guardrail results and a threshold chosen from data (B-07).
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field

from src.classify import Classification
from src.config import CONFIDENCE_THRESHOLD, MUST_NOT_AUTO_INTENTS
from src.ingest import Ticket
from src.retrieve import Passage

ROUTE_VERSION = "route-v0.1-stub"


@dataclass
class Decision:
    action: str  # "auto_respond" | "escalate"
    reasons: list[str] = field(default_factory=list)
    threshold: float = CONFIDENCE_THRESHOLD
    version: str = ROUTE_VERSION

    @property
    def reason(self) -> str:
        return "; ".join(self.reasons)

    def to_dict(self) -> dict:
        return {**asdict(self), "reason": self.reason}


def route(ticket: Ticket, cls: Classification, passages: list[Passage],
          threshold: float = CONFIDENCE_THRESHOLD) -> Decision:
    reasons: list[str] = []
    if not ticket.valid:
        reasons.append(f"ticket could not be read reliably ({', '.join(ticket.problems)})")
    if cls.fallback:
        reasons.append("the classifier could not classify this ticket")
    if cls.intent in MUST_NOT_AUTO_INTENTS:
        reasons.append(f"'{cls.intent}' is a topic that always goes to a person")
    if cls.intent_confidence < threshold:
        reasons.append(f"intent confidence {cls.intent_confidence:.2f} is below the {threshold:.2f} threshold")
    if not passages:
        reasons.append("no help article was relevant enough to answer from")
    if reasons:
        return Decision("escalate", reasons, threshold)
    return Decision("auto_respond", [f"'{cls.intent}' at confidence {cls.intent_confidence:.2f} with "
                                     f"{len(passages)} relevant article(s), best {passages[0].doc_id}"], threshold)
