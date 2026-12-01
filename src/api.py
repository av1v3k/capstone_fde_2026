"""FR-13: HTTP interface. Start with `python -m src.api` (port 8000; docs at /docs, Prometheus metrics at /metrics).

POST /tickets accepts one ticket in the dataset schema and returns the decision with either the reply that would be
sent or the hand-over packet. Labels, if present, are ignored. Every decision is written to the decision log
(DATABASE_URL, default storage/decisions.db). The kill switch (AUTO_RESPOND_ENABLED) is read on every request.
"""
from __future__ import annotations

import os
from functools import lru_cache
from typing import Any

from fastapi import FastAPI
from prometheus_client import make_asgi_app

from src.config import auto_respond_enabled
from src.ingest import normalise

app = FastAPI(title="CloudServe support resolution", version="1.0",
              description="Classifies, answers from the help articles with citations, or escalates with context.")
app.mount("/metrics", make_asgi_app())


@lru_cache(maxsize=1)
def pipeline():
    from src.logging_store import DecisionLog
    from src.pipeline import Pipeline

    return Pipeline(log=DecisionLog(run_id="api"))


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "auto_respond_enabled": auto_respond_enabled()}


@app.post("/tickets")
def handle_ticket(ticket: dict[str, Any]) -> dict:
    raw = {k: v for k, v in ticket.items() if k not in ("labels", "history")}  # never let labels reach decisions
    r = pipeline().process(normalise(raw))
    return {k: r[k] for k in ("ticket_id", "channel", "classification", "passages", "decision", "reply",
                              "escalation_packet", "guardrails", "latency_s")}


def main() -> None:
    import uvicorn

    uvicorn.run(app, host=os.getenv("API_HOST", "127.0.0.1"), port=int(os.getenv("API_PORT", "8000")))


if __name__ == "__main__":
    main()
