"""The control page back end: who may use it, data upload checks, settings, jobs and runs."""
import json
import sys

import pytest
from fastapi.testclient import TestClient

from src import admin, api, config
from src import workspace as ws

H = {"X-CloudServe-UI": "1"}


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(ws, "UPLOAD_DIR", tmp_path / "data")
    monkeypatch.setattr(ws, "DATA_DIR", tmp_path / "none")
    monkeypatch.setattr(ws, "RESULTS_DIR", tmp_path / "results")
    monkeypatch.setattr(ws, "JOB_DIR", tmp_path / "jobs")
    monkeypatch.setattr(ws, "JOBS", ws.Jobs())
    monkeypatch.setattr(admin, "KILL_SWITCH_FILE", config.KILL_SWITCH_FILE)
    monkeypatch.setattr(config, "REVIEW_ALL_FILE", tmp_path / "REVIEW_ALL")
    monkeypatch.setattr(admin, "REVIEW_ALL_FILE", tmp_path / "REVIEW_ALL")
    monkeypatch.setattr(admin, "_reload_pipeline", lambda *a: None)
    return TestClient(api.app)


def test_needs_the_page_header(client):
    assert client.get("/admin/data").status_code == 403
    assert client.get("/admin/data", headers=H).status_code == 200


def test_upload_is_checked_and_used(client):
    bad = client.post("/admin/data/documentation", headers=H, json={"rows": [{"doc_id": "D1"}]})
    assert bad.status_code == 422 and "missing" in bad.json()["detail"]
    good = client.post("/admin/data/documentation", headers=H,
                       json={"rows": [{"doc_id": "D1", "title": "T", "content": "Body"}]})
    assert good.status_code == 200 and good.json()["source"] == "uploaded" and good.json()["count"] == 1
    assert client.delete("/admin/data/documentation", headers=H).json()["path"] is None


def test_training_needs_tickets_with_labels(client):
    r = client.post("/admin/data/development", headers=H, json={"rows": [{"ticket_id": "1", "channel": "chat", "body": "x"}]})
    assert r.status_code == 422 and "labels" in r.json()["detail"]
    assert client.post("/admin/train", headers=H).status_code == 409


def test_settings_switch_the_kill_switch_and_review_mode(client):
    off = client.post("/admin/settings", headers=H, json={"auto_respond": False, "review_all": True}).json()
    assert off == {"auto_respond": False, "review_all": True, "env_override": False}
    assert config.review_mode() == "all" and not config.auto_respond_enabled()
    on = client.post("/admin/settings", headers=H, json={"auto_respond": True, "review_all": False}).json()
    assert on["auto_respond"] and not on["review_all"]


def test_one_job_at_a_time_and_its_log(client):
    job = ws.JOBS.start("tests", "demo", [sys.executable, "-c", "import time; print('hello'); time.sleep(1)"])
    with pytest.raises(RuntimeError):
        ws.JOBS.start("tests", "second", [sys.executable, "-c", "pass"])
    import time
    for _ in range(50):
        if ws.JOBS.view(job["id"])["state"] != "running":
            break
        time.sleep(0.1)
    v = client.get(f"/admin/jobs/{job['id']}", headers=H).json()
    assert v["state"] == "done" and "hello" in v["log_tail"] and "log" not in v


def test_runs_are_listed_and_files_cannot_escape(client):
    d = ws.RESULTS_DIR / "ui-x" / "20261206T000000Z"
    d.mkdir(parents=True)
    (d / "metrics.json").write_text(json.dumps({"meta": {"started_at": "2026", "input": "/a/v.json"},
                                                "volume": {"processed": 2, "auto_respond": 1}}))
    (d / "metrics.md").write_text("# report")
    runs = client.get("/admin/runs", headers=H).json()
    assert runs[0]["id"] == "ui-x/20261206T000000Z" and runs[0]["processed"] == 2
    assert client.get("/admin/runs/ui-x/20261206T000000Z/files/metrics.md", headers=H).text == "# report"
    assert client.get("/admin/runs/ui-x/20261206T000000Z/files/..%2F..%2F.env", headers=H).status_code == 404
    assert client.get("/admin/runs/../../src", headers=H).status_code == 404


def test_setup_never_returns_keys(client, monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "secret-value-123")
    body = client.get("/admin/setup", headers=H).text
    assert "secret-value-123" not in body and '"GROQ_API_KEY":true' in body.replace(" ", "")
