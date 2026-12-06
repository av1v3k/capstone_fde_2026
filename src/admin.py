"""Control page back end: everything the README does on the command line, as buttons.

These routes change files and start programs, so two rules apply to every one of them:
1. The request must come from this computer.
2. It must carry the header X-CloudServe-UI. A web page on another site cannot add that header without the
   browser asking this API first, and this API never says yes, so other sites cannot use these routes.
Keys are never returned: only whether each one is set.
"""
from __future__ import annotations

import json
import os
import sqlite3
import subprocess
import sys

import requests
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse
from prometheus_client import REGISTRY

from src import workspace as ws
from src.config import DATA_DIR, KILL_SWITCH_FILE, REVIEW_ALL_FILE, ROOT, auto_respond_enabled, review_mode

LOCAL = {"127.0.0.1", "::1", "localhost", "testclient"}


def guard(request: Request) -> None:
    host = request.client.host if request.client else ""
    if host not in LOCAL:
        raise HTTPException(403, "The control page works only on this computer.")
    if request.headers.get("x-cloudserve-ui") != "1":
        raise HTTPException(403, "Use the control page to do this.")


router = APIRouter(prefix="/admin", dependencies=[Depends(guard)], include_in_schema=False)


def _reload_pipeline(_job=None) -> None:
    from src import api
    api.pipeline.cache_clear()


def _key_set(name: str) -> bool:
    v = os.getenv(name, "").strip()
    return bool(v) and v != "your_key_here"


# ---- 1. setup ------------------------------------------------------------------------------------------------

@router.get("/setup")
def setup() -> dict:
    data = {k: ws.data_path(k) is not None for k in ws.DATA_FILES}
    trained = ws.model_trained()
    tests = ws.JOBS.latest("tests")
    mon = monitoring_status()
    steps = [
        {"tab": "data", "title": "Input data found", "done": all(data.values()),
         "detail": ", ".join(f"{k}: {'found' if v else 'missing'}" for k, v in data.items())},
        {"tab": "train", "title": "Search index built", "done": ws.index_built(),
         "detail": "Built for the current help articles" if ws.index_built() else "Not built yet"},
        {"tab": "train", "title": "Classifier trained", "done": trained is not None,
         "detail": f"Trained {trained['trained_at']}, threshold {trained['route_threshold']}" if trained else "Not trained yet"},
        {"tab": "tests", "title": "Tests passed", "done": bool(tests and tests["state"] == "done"),
         "detail": "Not run in this session" if not tests else tests["state"]},
        {"tab": "monitoring", "title": "Monitoring running", "done": mon["prometheus"] and mon["grafana"],
         "detail": "Prometheus and Grafana" + (" are running" if mon["prometheus"] and mon["grafana"] else " are not running")},
    ]
    nxt = next((s for s in steps if not s["done"]), None)
    return {
        "python": sys.version.split()[0], "project_folder": str(ROOT), "data_dir": str(DATA_DIR),
        "keys": {"GROQ_API_KEY": _key_set("GROQ_API_KEY"), "OPENROUTER_API_KEY": _key_set("OPENROUTER_API_KEY")},
        "steps": steps, "next": nxt, "job": ws.JOBS.latest(),
    }


@router.post("/model-check")
def model_check() -> dict:
    """Asks each model service whether the key works, without using any of the free allowance."""
    out = {}
    checks = {"GROQ_API_KEY": "https://api.groq.com/openai/v1/models", "OPENROUTER_API_KEY": "https://openrouter.ai/api/v1/key"}
    for name, url in checks.items():
        if not _key_set(name):
            out[name] = {"configured": False, "ok": False, "message": "Not set in .env"}
            continue
        try:
            r = requests.get(url, headers={"Authorization": f"Bearer {os.environ[name].strip()}"}, timeout=10)
            out[name] = {"configured": True, "ok": r.ok, "message": "Key works" if r.ok else f"Refused ({r.status_code})"}
        except requests.RequestException as exc:
            out[name] = {"configured": True, "ok": False, "message": f"Not reachable ({type(exc).__name__})"}
    return out


# ---- 2. data -------------------------------------------------------------------------------------------------

@router.get("/data")
def data() -> dict:
    return {"data_dir": str(DATA_DIR), "upload_dir": str(ws.UPLOAD_DIR),
            "files": [ws.describe_data(k) for k in ws.DATA_FILES]}


@router.post("/data/{kind}")
def upload(kind: str, body: dict) -> dict:
    if kind not in ws.DATA_FILES:
        raise HTTPException(404, "Unknown file")
    problems = ws.validate(kind, body.get("rows"))
    if problems:
        raise HTTPException(422, " ".join(problems))
    ws.save_upload(kind, body["rows"])
    if kind == "documentation":
        _reload_pipeline()
    return ws.describe_data(kind)


@router.delete("/data/{kind}")
def remove(kind: str) -> dict:
    if kind not in ws.DATA_FILES:
        raise HTTPException(404, "Unknown file")
    ws.remove_upload(kind)
    if kind == "documentation":
        _reload_pipeline()
    return ws.describe_data(kind)


# ---- 3. train ------------------------------------------------------------------------------------------------

def _start(kind, title, argv, extra=None, on_done=None) -> dict:
    try:
        return ws.JOBS.start(kind, title, argv, ws.child_env(), extra, on_done)
    except RuntimeError as exc:
        raise HTTPException(409, str(exc)) from exc


@router.post("/index")
def build_index() -> dict:
    if not ws.data_path("documentation"):
        raise HTTPException(409, "Add the help articles first (tab 2).")
    return _start("index", "Build the search index", [ws.python(), "-m", "scripts.build_index"], on_done=_reload_pipeline)


@router.post("/train")
def train() -> dict:
    dev = ws.data_path("development")
    if not dev:
        raise HTTPException(409, "Add the development tickets first (tab 2).")
    return _start("train", "Train the classifier", [ws.python(), "-m", "scripts.train_classifier", "--tickets", str(dev)],
                  on_done=_reload_pipeline)


@router.get("/model")
def model() -> dict:
    report = ROOT / "docs" / "classifier_report.md"
    return {"trained": ws.model_trained(), "report": report.read_text() if report.exists() else None}


# ---- 5. full runs --------------------------------------------------------------------------------------------

@router.post("/runs")
def start_run(body: dict) -> dict:
    source = body.get("input", "validation")
    path = ws.GUARDRAIL_TICKETS if source == "guardrail" else ws.data_path(source) if source in ws.DATA_FILES else None
    if not path:
        raise HTTPException(409, "That ticket file is not available. Add it in tab 2.")
    if not ws.model_trained():
        raise HTTPException(409, "Train the classifier first (tab 3).")
    pace = max(0.0, min(float(body.get("pace", 20)), 120.0))
    total = len(json.loads(path.read_text()))
    out = ws.RESULTS_DIR / f"ui-{os.urandom(3).hex()}"
    argv = [ws.python(), "-m", "evaluation.harness", "--input", str(path), "--output", str(out), "--pace", str(pace)]
    return _start("run", f"Full run: {path.name}", argv, {"out_dir": str(out), "total": total, "input": path.name})


@router.get("/runs")
def runs() -> list[dict]:
    return ws.list_runs()


@router.get("/runs/{run_id:path}/files/{name}")
def run_file(run_id: str, name: str):
    try:
        return FileResponse(ws.run_file(run_id, name), filename=name)
    except FileNotFoundError as exc:
        raise HTTPException(404, "File not found") from exc


@router.get("/runs/{run_id:path}")
def run(run_id: str) -> dict:
    try:
        return ws.run_detail(run_id)
    except FileNotFoundError as exc:
        raise HTTPException(404, "Run not found") from exc


# ---- jobs ----------------------------------------------------------------------------------------------------

@router.get("/jobs/latest")
def latest_job(kind: str | None = None) -> dict | None:
    return ws.JOBS.latest(kind)


@router.get("/jobs/{job_id}")
def job(job_id: str) -> dict:
    if job_id not in ws.JOBS.jobs:
        raise HTTPException(404, "Job not found")
    return ws.JOBS.view(job_id)


# ---- 8. decision log -----------------------------------------------------------------------------------------

@router.get("/log")
def log(source: str = "api", ticket: str = "", limit: int = 100) -> dict:
    from src.config import DATABASE_PATH
    try:
        db = DATABASE_PATH if source == "api" else ws.run_log_db(source)
    except FileNotFoundError as exc:
        raise HTTPException(404, "Run not found") from exc
    if not db.exists():
        return {"rows": [], "total": 0}
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        where, args = ("WHERE ticket_id = ?", [ticket]) if ticket else ("", [])
        total = con.execute(f"SELECT COUNT(*) FROM decisions {where}", args).fetchone()[0]
        cols = ["created_at", "ticket_id", "stage", "action_taken", "reason", "prediction", "confidence",
                "threshold_applied", "prompt_version", "model_name"]
        rows = con.execute(f"SELECT {', '.join(cols)} FROM decisions {where} ORDER BY rowid DESC LIMIT ?",
                           [*args, max(1, min(limit, 500))]).fetchall()
    finally:
        con.close()
    return {"rows": [dict(zip(cols, r)) for r in rows], "total": total}


# ---- 9. monitoring and settings ------------------------------------------------------------------------------

def _up(url: str) -> bool:
    try:
        return requests.get(url, timeout=1).ok
    except requests.RequestException:
        return False


def monitoring_status() -> dict:
    return {"prometheus": _up("http://127.0.0.1:9090/-/ready"), "grafana": _up("http://127.0.0.1:3000/api/health"),
            "docker_found": ws.docker() is not None,
            "grafana_url": "http://localhost:3000/d/cloudserve-support", "prometheus_url": "http://localhost:9090/targets"}


@router.get("/monitoring")
def monitoring() -> dict:
    totals: dict[str, float] = {}
    guards: dict[str, float] = {}
    latency_sum = latency_count = provider = 0.0
    for metric in REGISTRY.collect():
        for s in metric.samples:
            if s.name == "tickets_processed_total":
                totals[s.labels["outcome"]] = totals.get(s.labels["outcome"], 0) + s.value
            elif s.name == "guardrail_blocks_total":
                guards[s.labels["guardrail"]] = s.value
            elif s.name == "response_seconds_sum":
                latency_sum = s.value
            elif s.name == "response_seconds_count":
                latency_count = s.value
            elif s.name == "provider_unavailable_total":
                provider = s.value
    return {**monitoring_status(), "tickets": totals, "guardrails": guards, "provider_unavailable": provider,
            "average_seconds": round(latency_sum / latency_count, 2) if latency_count else None,
            "job": ws.JOBS.latest("monitoring")}


@router.post("/monitoring/{action}")
def monitoring_action(action: str) -> dict:
    if action not in ("start", "stop"):
        raise HTTPException(404, "Unknown action")
    d = ws.docker()
    if not d:
        raise HTTPException(409, "Docker was not found. Install Rancher Desktop, open it, then try again.")
    probe = subprocess.run([d, "info"], capture_output=True, timeout=20)
    if probe.returncode != 0:
        raise HTTPException(409, "Docker is not running. Open Rancher Desktop, wait until it is ready, then try again.")
    args = ["up", "-d"] if action == "start" else ["down"]
    return _start("monitoring", f"{action.title()} Prometheus and Grafana",
                  [d, "compose", "-f", "monitoring/docker-compose.yml", *args])


@router.get("/settings")
def settings() -> dict:
    return {"auto_respond": auto_respond_enabled(), "review_all": review_mode() not in {"", "off", "false", "0", "no"},
            "env_override": os.getenv("AUTO_RESPOND_ENABLED", "true").lower() in {"0", "false", "no", "off"}}


@router.post("/settings")
def change_settings(body: dict) -> dict:
    if "auto_respond" in body:
        if body["auto_respond"]:
            KILL_SWITCH_FILE.unlink(missing_ok=True)
        else:
            KILL_SWITCH_FILE.parent.mkdir(parents=True, exist_ok=True)
            KILL_SWITCH_FILE.touch()
    if "review_all" in body:
        if body["review_all"]:
            REVIEW_ALL_FILE.parent.mkdir(parents=True, exist_ok=True)
            REVIEW_ALL_FILE.touch()
        else:
            REVIEW_ALL_FILE.unlink(missing_ok=True)
    return settings()


# ---- 10. tests -----------------------------------------------------------------------------------------------

@router.post("/tests")
def run_tests() -> dict:
    return _start("tests", "Run the automated tests", [ws.python(), "-m", "pytest", "tests", "-q", "-p", "no:cacheprovider"])
