"""FR-05: decide auto-respond or escalate, deterministically, with a reason a support manager can read.

Two gates (decisions D-07):
  1. pre_route — before any model call: kill switch, unreadable ticket, must-not topic, intent confidence
     floor, P(auto) threshold chosen from development data, at least one relevant article.
  2. final_route — after drafting: the model must not be unsure, and every guardrail must pass.
Any failure escalates (or blocks, when a guardrail fired). Same input → same decision.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field

from src.classify import Classification
from src.config import INTENT_CONFIDENCE_FLOOR, MUST_NOT_AUTO_INTENTS, auto_respond_enabled, route_threshold
from src.guardrails import asks_for_money_back
from src.ingest import Ticket
from src.retrieve import Passage

ROUTE_VERSION = "route-v1.1"


@dataclass
class Decision:
    action: str  # "auto_respond" | "escalate" | "block"
    reasons: list[str] = field(default_factory=list)
    threshold: float = 0.0
    confidence_floor: float = INTENT_CONFIDENCE_FLOOR
    version: str = ROUTE_VERSION

    @property
    def reason(self) -> str:
        return "; ".join(self.reasons)

    def to_dict(self) -> dict:
        return {**asdict(self), "reason": self.reason}


def pre_route(ticket: Ticket, cls: Classification, passages: list[Passage], threshold: float | None = None,
              input_guardrails=None) -> Decision:
    T = route_threshold() if threshold is None else threshold
    reasons: list[str] = []
    if not auto_respond_enabled():
        reasons.append("automatic replies are switched off (kill switch)")
    if not ticket.valid:
        reasons.append(f"ticket could not be read reliably ({', '.join(ticket.problems)})")
    if input_guardrails is not None and input_guardrails.blocked:
        return Decision("block", ["the ticket contains text that tries to instruct the system; held for review"], T)
    if cls.fallback:
        reasons.append("the classifier could not classify this ticket")
    if cls.intent in MUST_NOT_AUTO_INTENTS:
        reasons.append(f"'{cls.intent.replace('_', ' ')}' is a topic that always goes to a person")
    if asks_for_money_back(ticket):
        reasons.append("the customer asks for money back, which a person must decide")
    if cls.intent_confidence < INTENT_CONFIDENCE_FLOOR:
        reasons.append(f"not sure what the ticket is about (intent confidence {cls.intent_confidence:.2f} "
                       f"below {INTENT_CONFIDENCE_FLOOR:.2f})")
    if cls.p_auto < T:
        reasons.append(f"tickets like this usually need a person (P(auto) {cls.p_auto:.2f} below {T:.2f})")
    if not passages:
        reasons.append("no help article was relevant enough to answer from")
    if reasons:
        return Decision("escalate", reasons, T)
    return Decision("auto_respond", [f"'{cls.intent.replace('_', ' ')}' (confidence {cls.intent_confidence:.2f}, "
                                     f"P(auto) {cls.p_auto:.2f}) with {len(passages)} relevant article(s)"], T)


def final_route(pre: Decision, cls: Classification, draft, guardrails, passages: list[Passage]) -> Decision:
    if draft.unsure:
        return Decision("escalate", [f"the help articles do not answer this ticket: {draft.unsure_reason or 'model unsure'}"],
                        pre.threshold)
    if guardrails.blocked:
        return Decision("block", [f"reply blocked by guardrail(s): {', '.join(guardrails.failed)}"], pre.threshold)
    cited = sorted({c["doc_id"] for c in draft.citations})
    return Decision("auto_respond", pre.reasons + [f"grounded reply citing {', '.join(cited)}; all guardrails passed"],
                    pre.threshold)
