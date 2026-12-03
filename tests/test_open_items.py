from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from src import api, config
from src import llm as llm_mod
from src.ingest import normalise
from src.llm import LLMClient
from src.logging_store import DecisionLog
from src.pipeline import Pipeline
from tests.conftest import GOOD_AUTH_ANSWER, FakeLLM

AUTH = {"ticket_id": "A1", "channel": "email", "subject": "Cannot log in", "body": "I cannot log in, it says invalid credentials"}


def test_kill_switch_file_stops_a_running_pipeline(classifier, retriever, fake_llm):
    p = Pipeline(classifier, retriever, fake_llm)
    assert p.process(normalise(AUTH))["decision"]["action"] == "auto_respond"
    config.KILL_SWITCH_FILE.touch()
    assert p.process(normalise(AUTH))["decision"]["action"] == "escalate"


def test_kill_switch_used_while_drafting_still_stops_the_reply(classifier, retriever):
    class Slow(FakeLLM):
        def complete_json(self, *a):
            config.KILL_SWITCH_FILE.touch()
            return super().complete_json(*a)
    r = Pipeline(classifier, retriever, Slow({"PR-01": GOOD_AUTH_ANSWER})).process(normalise(AUTH))
    assert r["reply"] is None and "kill switch" in r["decision"]["reason"]


@pytest.mark.parametrize("value", ["all", "ALL", "typo"])
def test_review_mode_sends_the_draft_to_a_person(classifier, retriever, fake_llm, monkeypatch, value):
    monkeypatch.setenv("REVIEW_MODE", value)
    r = Pipeline(classifier, retriever, fake_llm).process(normalise(AUTH))
    assert r["reply"] is None and r["escalation_packet"]["draft"]


def test_log_works_from_many_threads(tmp_path):
    log = DecisionLog(tmp_path / "d.db", run_id="t")
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(lambda i: log.record(f"T{i}", "final", "escalate", "x"), range(40)))
    assert log.reconcile()["tickets_with_final_decision"] == 40


def test_escalated_ticket_waits_for_a_person_until_closed(classifier, retriever, fake_llm, tmp_path, monkeypatch):
    p = Pipeline(classifier, retriever, fake_llm, DecisionLog(tmp_path / "d.db", run_id="t"))
    monkeypatch.setattr(api, "pipeline", lambda: p)
    c = TestClient(api.app)
    c.post("/tickets", json={"ticket_id": "S", "channel": "chat", "body": "someone accessed our account without permission"})
    items = c.get("/queue").json()
    assert [i["ticket_id"] for i in items] == ["S"] and items[0]["reasons"]
    assert c.post(f"/queue/{items[0]['id']}/done", json={"person": "Daniel", "outcome": "called customer"}).status_code == 200
    assert c.get("/queue").json() == []


def test_same_ticket_same_decision_even_if_the_model_changes_its_words(classifier, retriever, tmp_path, monkeypatch):
    import json
    bad = {**GOOD_AUTH_ANSWER, "answer": "We will refund last month."}
    answers = iter([GOOD_AUTH_ANSWER, bad, bad, bad])

    class R:
        status_code = 200
        def raise_for_status(self): pass
        def json(self): return {"model": "m", "choices": [{"message": {"content": json.dumps(next(answers))}}]}
    monkeypatch.setattr(llm_mod.requests, "post", lambda *a, **k: R())
    runs = [Pipeline(classifier, retriever, LLMClient(models=["m"], cache_dir=tmp_path, min_interval=0, api_key="k"))
            .process(normalise(AUTH))["decision"] for _ in range(2)]
    assert runs[0] == runs[1]
