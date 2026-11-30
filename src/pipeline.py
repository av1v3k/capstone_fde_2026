"""Runs one ticket through ingest → classify → retrieve → route. Never raises for a single ticket."""
from __future__ import annotations

import time
import traceback

from src.classify import Classifier
from src.ingest import Ticket
from src.retrieve import Retriever
from src.route import Decision, route


class Pipeline:
    def __init__(self, classifier: Classifier | None = None, retriever: Retriever | None = None):
        self.classifier = classifier or Classifier()
        self.retriever = retriever or Retriever()

    def process(self, ticket: Ticket) -> dict:
        start = time.perf_counter()
        try:
            cls = self.classifier.predict(ticket)
            passages = self.retriever.search(ticket.text) if ticket.valid else []
            decision = route(ticket, cls, passages)
            error = None
        except Exception as exc:  # A11: a failure on one ticket escalates it and the run continues
            cls, passages = None, []
            decision = Decision("escalate", [f"internal error, escalated for safety: {type(exc).__name__}"])
            error = traceback.format_exc(limit=3)
        return {
            "ticket_id": ticket.ticket_id,
            "channel": ticket.channel,
            "customer_tier": ticket.customer_tier,
            "customer_region": ticket.customer_region,
            "language_fluency": ticket.language_fluency,
            "text_length": len(ticket.text),
            "received_at": ticket.received_at,
            "classification": cls.to_dict() if cls else None,
            "passages": [{"doc_id": p.doc_id, "chunk_id": p.chunk_id, "score": p.score} for p in passages],
            "decision": decision.to_dict(),
            "latency_s": round(time.perf_counter() - start, 4),
            "error": error,
            "labels": ticket.labels,
        }
