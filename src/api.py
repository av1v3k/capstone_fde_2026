"""FR-13: HTTP interface. Start with `python -m src.api` (port 8000; page at /ui/, docs at /docs, metrics at /metrics).

POST /tickets accepts one ticket in the dataset schema and returns the decision with either the reply that would be
sent or the hand-over packet. Labels, if present, are ignored. Every decision is written to the decision log
(DATABASE_URL, default storage/decisions.db). Creating storage/AUTO_RESPOND_OFF stops automatic replies at once (kill switch).
"""
from __future__ import annotations

import os
from pathlib import Path
from functools import lru_cache
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from prometheus_client import make_asgi_app

from src.config import auto_respond_enabled
from src.ingest import normalise

app = FastAPI(title="CloudServe support resolution", version="1.0",
              description="Classifies, answers from the help articles with citations, or escalates with context.")
app.mount("/metrics", make_asgi_app())

# React demo page (source in ui/, built into src/static/ui with `cd ui && npm run build`).
UI_DIR = Path(__file__).parent / "static" / "ui"
if (UI_DIR / "index.html").exists():
    app.mount("/ui", StaticFiles(directory=UI_DIR, html=True), name="ui")


@app.get("/", include_in_schema=False)
def home():
    return RedirectResponse("/ui/" if (UI_DIR / "index.html").exists() else "/docs")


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
    if r["decision"]["action"] != "auto_respond" and pipeline().log:
        pipeline().log.send_to_person(r["ticket_id"], {"reasons": r["decision"]["reasons"], **(r["escalation_packet"] or {})})
    return {k: r[k] for k in ("ticket_id", "channel", "classification", "passages", "decision", "reply",
                              "escalation_packet", "guardrails", "latency_s")}


@app.get("/queue")
def queue() -> list[dict]:
    """Tickets waiting for a person, most urgent first."""
    return pipeline().log.waiting()


@app.post("/queue/{item}/done")
def queue_done(item: str, body: dict[str, str]) -> dict:
    if not pipeline().log.close_item(item, body.get("person", "unknown"), body.get("outcome", "")):
        raise HTTPException(404, "no waiting item with that id")
    return {"status": "done"}


@app.post("/corrections")
def correct(body: dict[str, str]) -> dict:
    """Feedback loop: a person says what the right topic, route or answer was. Reviewed before any retraining."""
    if not body.get("ticket_id") or not body.get("person"):
        raise HTTPException(422, "ticket_id and person are needed")
    route = body.get("correct_route")
    if route not in (None, "auto_respond", "escalate"):
        raise HTTPException(422, "correct_route must be auto_respond or escalate")
    return {"id": pipeline().log.record_correction(body["ticket_id"], body["person"], body.get("correct_intent"), route,
                                                   body.get("correct_answer"), body.get("note"))}


@app.get("/corrections")
def corrections() -> list[dict]:
    return pipeline().log.corrections()


def main() -> None:
    import uvicorn

    uvicorn.run(app, host=os.getenv("API_HOST", "127.0.0.1"), port=int(os.getenv("API_PORT", "8000")))


if __name__ == "__main__":
    main()
