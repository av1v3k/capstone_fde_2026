"""FR-01: normalise tickets from all four channels into one internal representation."""
from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path
from typing import Any, Iterable

from pydantic import BaseModel, Field

from src.config import CHANNELS

_CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


class Ticket(BaseModel):
    ticket_id: str
    channel: str
    subject: str = ""
    body: str = ""
    received_at: str | None = None
    customer_id: str | None = None
    customer_name: str = ""  # used only to keep names out of replies
    customer_tier: str = "unknown"
    customer_region: str = "unknown"
    language_fluency: str = "unknown"
    labels: dict[str, Any] = Field(default_factory=dict)  # kept for evaluation only, never used for decisions
    valid: bool = True
    problems: list[str] = Field(default_factory=list)

    @property
    def text(self) -> str:
        """Subject and body joined; chat tickets have no subject."""
        return f"{self.subject}\n{self.body}".strip() if self.subject else self.body


def _clean(value: Any) -> str:
    if value is None:
        return ""
    text = unicodedata.normalize("NFKC", str(value))
    text = _CONTROL.sub(" ", text)
    return re.sub(r"[ \t]+", " ", text).strip()


def normalise(raw: Any, index: int = 0) -> Ticket:
    """Never raises. Records problems and marks the ticket invalid instead, so it is escalated."""
    problems: list[str] = []
    if not isinstance(raw, dict):
        return Ticket(ticket_id=f"MALFORMED-{index:04d}", channel="unknown", valid=False,
                      problems=[f"record is {type(raw).__name__}, not an object"])

    ticket_id = _clean(raw.get("ticket_id")) or f"NOID-{index:04d}"
    if not raw.get("ticket_id"):
        problems.append("missing ticket_id")

    channel = _clean(raw.get("channel")).lower()
    if channel not in CHANNELS:
        problems.append(f"unknown channel {channel!r}")
        channel = channel or "unknown"

    subject, body = _clean(raw.get("subject")), _clean(raw.get("body"))
    if not body and not subject:
        problems.append("empty subject and body")

    return Ticket(
        ticket_id=ticket_id,
        channel=channel,
        subject=subject,
        body=body,
        received_at=raw.get("received_at"),
        customer_id=raw.get("customer_id"),
        customer_name=_clean(raw.get("customer_name")),
        customer_tier=_clean(raw.get("customer_tier")) or "unknown",
        customer_region=_clean(raw.get("customer_region")) or "unknown",
        language_fluency=_clean(raw.get("language_fluency")) or "unknown",
        labels=raw.get("labels") or {},
        valid=not any(p.startswith(("empty", "record is")) for p in problems),
        problems=problems,
    )


def load_tickets(path: str | Path) -> list[Ticket]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(data, dict):  # tolerate {"tickets": [...]}
        data = data.get("tickets", [])
    return [normalise(r, i) for i, r in enumerate(data)]


def iter_texts(tickets: Iterable[Ticket]) -> list[str]:
    return [t.text for t in tickets]
