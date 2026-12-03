"""FR-09: persistent decision log (Governance Framework §1 minimum record). One row per stage per ticket."""
from __future__ import annotations

import json
import sqlite3
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path

from src.config import DATABASE_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS decisions (
    decision_id TEXT PRIMARY KEY,
    created_at TEXT NOT NULL,
    run_id TEXT,
    ticket_id TEXT NOT NULL,
    stage TEXT NOT NULL,              -- ingest | classification | retrieval | routing | generation | validation | final
    input_summary TEXT,
    model_name TEXT,
    model_version TEXT,
    prediction TEXT,
    confidence REAL,
    alternatives TEXT,
    sources_used TEXT,
    threshold_applied REAL,
    action_taken TEXT NOT NULL,       -- continue | auto_respond | escalate | block
    reason TEXT NOT NULL,
    guardrail_results TEXT,
    prompt_version TEXT,
    requirement_ids TEXT
);
CREATE TABLE IF NOT EXISTS person_queue (
    decision_id TEXT PRIMARY KEY, ticket_id TEXT NOT NULL, created_at TEXT NOT NULL,
    packet TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'waiting', handled_by TEXT, outcome TEXT
);
CREATE TABLE IF NOT EXISTS corrections (
    correction_id TEXT PRIMARY KEY, ticket_id TEXT NOT NULL, created_at TEXT NOT NULL, person TEXT NOT NULL,
    correct_intent TEXT, correct_route TEXT, correct_answer TEXT, note TEXT
);
CREATE INDEX IF NOT EXISTS ix_decisions_ticket ON decisions(ticket_id, stage);
"""


class DecisionLog:
    def __init__(self, path: str | Path = DATABASE_PATH, run_id: str | None = None):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(self.path, check_same_thread=False)  # FastAPI uses several threads
        self._lock = threading.Lock()
        self.conn.executescript(SCHEMA)
        self.run_id = run_id

    def record(self, ticket_id: str, stage: str, action: str, reason: str, *, input_summary: str = "",
               model_name: str | None = None, model_version: str | None = None, prediction: str | None = None,
               confidence: float | None = None, alternatives=None, sources=None, threshold: float | None = None,
               guardrails=None, prompt_version: str | None = None, requirement_ids=()) -> str:
        decision_id = uuid.uuid4().hex
        self._write(
            "INSERT INTO decisions VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (decision_id, datetime.now(timezone.utc).isoformat(timespec="seconds"), self.run_id, ticket_id, stage,
             input_summary[:200], model_name, model_version, prediction, confidence,
             json.dumps(alternatives) if alternatives is not None else None,
             json.dumps(sources) if sources is not None else None, threshold, action, reason,
             json.dumps(guardrails) if guardrails is not None else None, prompt_version, json.dumps(list(requirement_ids))),
        )
        return decision_id

    def _write(self, sql: str, args: tuple) -> int:
        with self._lock:
            n = self.conn.execute(sql, args).rowcount
            self.conn.commit()
            return n

    # The hand-off to a person: every escalated or blocked ticket waits here until someone closes it.
    def send_to_person(self, ticket_id: str, packet: dict) -> str:
        item = uuid.uuid4().hex
        self._write("INSERT INTO person_queue (decision_id, ticket_id, created_at, packet) VALUES (?,?,?,?)",
                    (item, ticket_id, datetime.now(timezone.utc).isoformat(timespec="seconds"), json.dumps(packet)))
        return item

    def waiting(self) -> list[dict]:
        with self._lock:
            rows = self.conn.execute("SELECT decision_id, ticket_id, created_at, packet FROM person_queue "
                                     "WHERE status='waiting'").fetchall()
        items = [{"id": a, "ticket_id": b, "created_at": c, **json.loads(d)} for a, b, c, d in rows]
        rank = {"high": 0, "medium": 1, "low": 2}
        return sorted(items, key=lambda x: (rank.get((x.get("urgency") or {}).get("value"), 1), x["created_at"]))

    def close_item(self, item: str, person: str, outcome: str) -> bool:
        return self._write("UPDATE person_queue SET status='done', handled_by=?, outcome=? "
                           "WHERE decision_id=? AND status='waiting'", (person, outcome, item)) == 1

    def record_correction(self, ticket_id: str, person: str, intent=None, route=None, answer=None, note=None) -> str:
        item = uuid.uuid4().hex
        self._write("INSERT INTO corrections VALUES (?,?,?,?,?,?,?,?)",
                    (item, ticket_id, datetime.now(timezone.utc).isoformat(timespec="seconds"), person, intent, route, answer, note))
        return item

    def corrections(self) -> list[dict]:
        keys = ("id", "ticket_id", "created_at", "person", "correct_intent", "correct_route", "correct_answer", "note")
        with self._lock:
            return [dict(zip(keys, r)) for r in self.conn.execute("SELECT * FROM corrections ORDER BY rowid")]

    def reconcile(self) -> dict:
        q = lambda sql: self.conn.execute(sql, (self.run_id,)).fetchall()
        by_stage = dict(q("SELECT stage, COUNT(*) FROM decisions WHERE run_id IS ? GROUP BY stage"))
        final = q("SELECT action_taken, COUNT(*) FROM decisions WHERE run_id IS ? AND stage='final' GROUP BY action_taken")
        tickets_final = q("SELECT COUNT(DISTINCT ticket_id) FROM decisions WHERE run_id IS ? AND stage='final'")[0][0]
        return {"rows_by_stage": by_stage, "final_actions": dict(final), "tickets_with_final_decision": tickets_final}

    def close(self) -> None:
        self.conn.close()
