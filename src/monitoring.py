"""Prometheus metrics (Setup Guide §06). Exposed by the API at /metrics, and by the harness with --metrics-port."""
from __future__ import annotations

from prometheus_client import Counter, Histogram

from src.config import CHANNELS

TICKETS = Counter("tickets_processed_total", "Tickets processed", ["channel", "outcome"])
LATENCY = Histogram("response_seconds", "End-to-end processing time per ticket",
                    buckets=(0.05, 0.1, 0.25, 0.5, 1, 2, 3, 5, 10, 20, 40))
GUARDRAIL = Counter("guardrail_blocks_total", "Guardrail checks that failed", ["guardrail"])
CONFIDENCE = Histogram("intent_confidence", "Intent confidence of processed tickets (drift shows here first)",
                       buckets=(0.2, 0.4, 0.6, 0.7, 0.8, 0.9, 0.95, 0.99, 1.0))
PROVIDER_FAILURES = Counter("provider_unavailable_total", "Tickets escalated because no model provider answered")

# Start every counter at 0. Otherwise the first ticket appears as "already 1" and Prometheus sees no increase.
for _channel in CHANNELS:
    for _outcome in ("auto_respond", "escalate", "block"):
        TICKETS.labels(channel=_channel, outcome=_outcome)
for _name in ("private_data", "grounding", "instruction_integrity_input", "instruction_integrity_output",
              "tone_and_scope", "follow_up_promise", "confidence_floor"):
    GUARDRAIL.labels(guardrail=_name)


def observe(result: dict) -> None:
    """Record one pipeline result. Never raises: monitoring must not break ticket handling."""
    try:
        action = result["decision"]["action"]
        TICKETS.labels(channel=result.get("channel") or "unknown", outcome=action).inc()
        LATENCY.observe(result.get("latency_s") or 0.0)
        cls = result.get("classification")
        if cls:
            CONFIDENCE.observe(cls["intent_confidence"])
        for stage in ("input", "output"):
            for name in ((result.get("guardrails") or {}).get(stage) or {}).get("failed", []):
                GUARDRAIL.labels(guardrail=name).inc()
        if "provider unavailable" in result["decision"].get("reason", ""):
            PROVIDER_FAILURES.inc()
    except Exception:
        pass
