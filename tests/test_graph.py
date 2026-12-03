"""The LangGraph version of the pipeline: shape, paths, and what happens when a step breaks."""
from concurrent.futures import ThreadPoolExecutor

import pytest

from src import pipeline as mod
from src.ingest import normalise
from src.logging_store import DecisionLog
from src.pipeline import Pipeline
from tests.conftest import GOOD_AUTH_ANSWER, FakeLLM

AUTH = {"ticket_id": "A1", "channel": "email", "subject": "Cannot log in", "body": "I cannot log in, it says invalid credentials"}


def path(p, raw):
    return [name for step in p.graph.stream({"ticket": normalise(raw), "started": 0.0, "passages": []}) for name in step]


def test_answered_ticket_visits_every_gate(classifier, retriever, fake_llm):
    assert path(Pipeline(classifier, retriever, fake_llm), AUTH) == [
        "read_ticket", "classify", "retrieve", "check_input", "first_gate", "draft", "check_reply", "send_check",
        "reply", "record"]


def test_ticket_for_a_person_skips_the_model(classifier, retriever, fake_llm):
    steps = path(Pipeline(classifier, retriever, fake_llm), {**AUTH, "body": AUTH["body"] + " Please refund us."})
    assert "draft" not in steps and steps[-2:] == ["hand_over", "record"]


def test_no_route_to_reply_avoids_the_checks(classifier, retriever, fake_llm):
    edges = {(e.source, e.target) for e in Pipeline(classifier, retriever, fake_llm).graph.get_graph().edges}
    assert {a for a, b in edges if b == "reply"} == {"send_check"}
    assert {a for a, b in edges if b == "send_check"} == {"check_reply"}
    assert {a for a, b in edges if b == "check_reply"} == {"draft"}


@pytest.mark.parametrize("name", ["check_input", "pre_route", "generate", "check_output", "final_route",
                                  "auto_respond_enabled", "final_reply"])
def test_a_broken_step_sends_the_ticket_to_a_person(classifier, retriever, fake_llm, tmp_path, monkeypatch, name):
    def broken(*a, **k):
        raise RuntimeError("broken")
    monkeypatch.setattr(mod, name, broken)
    log = DecisionLog(tmp_path / "d.db", run_id="t")
    r = Pipeline(classifier, retriever, fake_llm, log).process(normalise(AUTH))
    assert r["decision"]["action"] == "escalate" and "internal error" in r["decision"]["reason"]
    assert r["reply"] is None and r["error"] and r["escalation_packet"]["reasons"]
    assert r["classification"]  # earlier work is kept
    assert log.reconcile()["tickets_with_final_decision"] == 1


def test_broken_graph_still_records_a_decision(classifier, retriever, fake_llm, tmp_path, monkeypatch):
    log = DecisionLog(tmp_path / "d.db", run_id="t")
    p = Pipeline(classifier, retriever, fake_llm, log)

    class Broken:
        def invoke(self, s):
            raise RuntimeError("graph")
    p.graph = Broken()
    r = p.process(normalise(AUTH))
    assert r["decision"]["action"] == "escalate" and log.reconcile()["tickets_with_final_decision"] == 1


def test_tracing_is_off_even_if_the_environment_asks_for_it(classifier, retriever, monkeypatch):
    from langsmith.utils import tracing_is_enabled
    monkeypatch.setenv("LANGSMITH_TRACING", "true")
    seen = []

    class Spy(FakeLLM):
        def complete_json(self, *a):
            seen.append(tracing_is_enabled())
            return super().complete_json(*a)
    Pipeline(classifier, retriever, Spy({"PR-01": GOOD_AUTH_ANSWER})).process(normalise(AUTH))
    assert seen and not any(seen)


def test_tickets_at_the_same_time_do_not_mix(classifier, retriever, fake_llm):
    p = Pipeline(classifier, retriever, fake_llm)
    p.process(normalise(AUTH))  # load the models first
    with ThreadPoolExecutor(6) as ex:
        out = list(ex.map(lambda i: p.process(normalise({**AUTH, "ticket_id": f"T{i}"})), range(24)))
    assert [r["ticket_id"] for r in out] == [f"T{i}" for i in range(24)]
