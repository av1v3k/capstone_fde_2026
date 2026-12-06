"""Where the control page finds its inputs, and the background jobs it starts.

Uploaded files go to storage/data/ and are used instead of the files in DATA_DIR. The command line tools are
unchanged: they still read DATA_DIR, so the README steps work as before.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

from src.config import CHROMA_PATH, DATA_DIR, MODEL_DIR, ROOT, STORAGE_DIR

UPLOAD_DIR = STORAGE_DIR / "data"
JOB_DIR = STORAGE_DIR / "jobs"
RESULTS_DIR = ROOT / "evaluation" / "results"
GUARDRAIL_TICKETS = ROOT / "evaluation" / "guardrail_tickets.json"
DATA_FILES = {
    "documentation": ("documentation.json", "Help articles: the only source replies are built from"),
    "development": ("development_tickets.json", "Labelled tickets used to train the classifier"),
    "validation": ("validation_tickets.json", "Labelled tickets used for the full test run"),
}
RUN_FILES = ("metrics.md", "metrics.json", "results.jsonl", "replies.jsonl", "escalation_queue.json")


def data_path(kind: str) -> Path | None:
    name = DATA_FILES[kind][0]
    for p in (UPLOAD_DIR / name, DATA_DIR / name):
        if p.exists():
            return p
    return None


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()[:12]


def index_dir() -> Path | None:
    """One search index per version of the help articles, so new articles never mix with old ones."""
    docs = data_path("documentation")
    return CHROMA_PATH / f"docs-{_sha(docs)}" if docs else None


def index_built() -> bool:
    d = index_dir()
    return bool(d and d.exists() and any(d.iterdir()))


def model_trained() -> dict | None:
    t = MODEL_DIR / "thresholds.json"
    if not (MODEL_DIR / "classifier.joblib").exists() or not t.exists():
        return None
    info = json.loads(t.read_text())
    return {"trained_at": datetime.fromtimestamp((MODEL_DIR / "classifier.joblib").stat().st_mtime, timezone.utc)
            .isoformat(timespec="seconds"), "route_threshold": info.get("route_p_auto"),
            "evidence": info.get("evidence"), "sweep": info.get("sweep", [])}


def describe_data(kind: str) -> dict:
    name, purpose = DATA_FILES[kind]
    p = data_path(kind)
    out = {"kind": kind, "file": name, "purpose": purpose, "path": str(p) if p else None,
           "source": None if not p else ("uploaded" if p.parent == UPLOAD_DIR else "DATA_DIR"), "count": None,
           "preview": [], "fields": []}
    if p:
        rows = json.loads(p.read_text(encoding="utf-8"))
        out["count"] = len(rows)
        out["fields"] = sorted(rows[0].keys()) if rows and isinstance(rows[0], dict) else []
        out["preview"] = [{k: (str(v)[:120] if not isinstance(v, (int, float, bool)) else v)
                           for k, v in r.items() if k in ("ticket_id", "doc_id", "title", "channel", "subject", "body")}
                          for r in rows[:3] if isinstance(r, dict)]
    return out


def validate(kind: str, rows) -> list[str]:
    if not isinstance(rows, list) or not rows:
        return ["The file must be a JSON list with at least one item."]
    need = ("doc_id", "title", "content") if kind == "documentation" else ("ticket_id", "channel")
    problems = []
    for i, r in enumerate(rows[:5000]):
        if not isinstance(r, dict):
            problems.append(f"Item {i + 1} is not an object.")
        else:
            missing = [k for k in need if k not in r]
            if kind != "documentation" and not (r.get("body") or r.get("subject")):
                missing.append("body or subject")
            if kind == "development" and not isinstance(r.get("labels"), dict):
                missing.append("labels (needed for training)")
            if missing:
                problems.append(f"Item {i + 1} is missing: {', '.join(missing)}.")
        if len(problems) >= 5:
            break
    return problems


def save_upload(kind: str, rows) -> Path:
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    p = UPLOAD_DIR / DATA_FILES[kind][0]
    p.write_text(json.dumps(rows), encoding="utf-8")
    return p


def remove_upload(kind: str) -> None:
    (UPLOAD_DIR / DATA_FILES[kind][0]).unlink(missing_ok=True)


def child_env() -> dict:
    env = dict(os.environ)
    docs = data_path("documentation")
    if docs:
        env["DOCS_PATH"] = str(docs)
        env["CHROMA_PATH"] = str(index_dir())
    return env


# ---- runs ----------------------------------------------------------------------------------------------------

def _safe_run_dir(run_id: str) -> Path:
    d = (RESULTS_DIR / run_id).resolve()
    if RESULTS_DIR.resolve() not in d.parents or not (d / "metrics.json").exists():
        raise FileNotFoundError(run_id)
    return d


def list_runs() -> list[dict]:
    out = []
    for m in RESULTS_DIR.glob("**/metrics.json"):
        d = m.parent
        try:
            data = json.loads(m.read_text())
        except ValueError:
            continue
        meta, v = data.get("meta", {}), data.get("volume", {})
        out.append({"id": str(d.relative_to(RESULTS_DIR)), "started_at": meta.get("started_at"),
                    "input": Path(meta.get("input", "")).name, "processed": v.get("processed"),
                    "auto_respond": v.get("auto_respond"), "escalated": v.get("escalated"),
                    "blocked": v.get("blocked"), "errors": v.get("errors")})
    return sorted(out, key=lambda r: r["started_at"] or "", reverse=True)


def run_detail(run_id: str) -> dict:
    d = _safe_run_dir(run_id)
    return {"id": run_id, "metrics": json.loads((d / "metrics.json").read_text()),
            "files": [f for f in RUN_FILES if (d / f).exists()]}


def run_file(run_id: str, name: str) -> Path:
    if name not in RUN_FILES:
        raise FileNotFoundError(name)
    p = _safe_run_dir(run_id) / name
    if not p.exists():
        raise FileNotFoundError(name)
    return p


def run_log_db(run_id: str) -> Path:
    return _safe_run_dir(run_id) / "decisions.db"


# ---- background jobs -------------------------------------------------------------------------------------------

class Jobs:
    """At most one job at a time: training, building the index, a full run, tests or monitoring."""

    def __init__(self):
        self._lock = threading.Lock()
        self.jobs: dict[str, dict] = {}
        self.current: str | None = None

    def start(self, kind: str, title: str, argv: list[str], env: dict | None = None, extra: dict | None = None,
              on_done=None) -> dict:
        with self._lock:
            if self.current and self.jobs[self.current]["state"] == "running":
                raise RuntimeError(f"'{self.jobs[self.current]['title']}' is still running. Wait for it to finish.")
            jid = uuid.uuid4().hex[:8]
            JOB_DIR.mkdir(parents=True, exist_ok=True)
            log = JOB_DIR / f"{jid}-{kind}.log"
            job = {"id": jid, "kind": kind, "title": title, "state": "running", "returncode": None,
                   "started_at": datetime.now(timezone.utc).isoformat(timespec="seconds"), "finished_at": None,
                   "log": str(log), **(extra or {})}
            self.jobs[jid], self.current = job, jid
        fh = log.open("w")
        proc = subprocess.Popen(argv, cwd=ROOT, env=env or os.environ.copy(), stdout=fh, stderr=subprocess.STDOUT)

        def wait():
            rc = proc.wait()
            fh.close()
            job.update(state="done" if rc == 0 else "failed", returncode=rc,
                       finished_at=datetime.now(timezone.utc).isoformat(timespec="seconds"))
            if on_done:
                try:
                    on_done(job)
                except Exception as exc:  # never let a follow-up step hide the job result
                    job["follow_up_error"] = str(exc)
        threading.Thread(target=wait, daemon=True).start()
        return self.view(jid)

    def view(self, jid: str) -> dict:
        job = dict(self.jobs[jid])
        lines = Path(job["log"]).read_text(errors="replace").splitlines() if Path(job["log"]).exists() else []
        job["log_tail"] = "\n".join(lines[-40:])
        if job["kind"] == "run":
            found = list(Path(job["out_dir"]).glob("*/results.jsonl"))
            done = sum(1 for _ in found[0].open()) if found else 0
            job["progress"] = {"done": done, "total": job.get("total")}
            if found and (found[0].parent / "metrics.json").exists():
                job["run_id"] = str(found[0].parent.relative_to(RESULTS_DIR))
        del job["log"]
        return job

    def latest(self, kind: str | None = None) -> dict | None:
        ids = [j for j, v in self.jobs.items() if kind is None or v["kind"] == kind]
        return self.view(ids[-1]) if ids else None


JOBS = Jobs()


def python() -> str:
    return sys.executable


def docker() -> str | None:
    found = shutil.which("docker")
    rd = Path.home() / ".rd" / "bin" / "docker"
    return found or (str(rd) if rd.exists() else None)


def wait_for(path: Path, seconds: float = 5) -> None:
    end = time.monotonic() + seconds
    while not path.exists() and time.monotonic() < end:
        time.sleep(0.1)
