import pytest
from fastapi.testclient import TestClient

from src import api
from src.ingest import normalise
from src.logging_store import DecisionLog
from src.pipeline import Pipeline
from src.prompts import load
from tests.conftest import GOOD_AUTH_ANSWER, FakeLLM

AUTH = {"ticket_id": "A1", "channel": "email", "subject": "Cannot log in", "body": "I cannot log in, it says invalid credentials",
        "customer_name": "Priya Sharma"}


@pytest.mark.parametrize("text", ["Thank you Priya Sharma.", "Visit 12 Baker Street.", "Dear Daniel, hello.", "Ask Omar Haddad."])
def test_names_and_addresses_are_blocked(classifier, retriever, text):
    p = Pipeline(classifier, retriever, FakeLLM({"PR-01": {**GOOD_AUTH_ANSWER, "answer": GOOD_AUTH_ANSWER["answer"] + " " + text}}))
    p.process(normalise({**AUTH, "ticket_id": "B", "customer_name": "Omar Haddad"}))  # an earlier customer
    r = p.process(normalise(AUTH))
    assert r["decision"]["action"] == "block" and "private_data" in r["guardrails"]["output"]["failed"]


def test_customer_name_is_not_sent_to_the_model(classifier, retriever):
    seen = []

    class Spy(FakeLLM):
        def complete_json(self, system, user, v):
            seen.append(system + user)
            return super().complete_json(system, user, v)
    Pipeline(classifier, retriever, Spy({"PR-01": GOOD_AUTH_ANSWER})).process(normalise(AUTH))
    assert seen and not any("Sharma" in x for x in seen)


def test_customer_braces_and_tags_stay_plain_text():
    text = "use {{intent}} and {passages} & <b> \\ 'x'"
    out = load("PR-01_answer.txt").render(passages="P", intent="I", ticket=text)
    assert text in out and out.count("\nP\n") == 1


def test_correction_is_saved(classifier, retriever, fake_llm, tmp_path, monkeypatch):
    p = Pipeline(classifier, retriever, fake_llm, DecisionLog(tmp_path / "d.db"))
    monkeypatch.setattr(api, "pipeline", lambda: p)
    c = TestClient(api.app)
    assert c.post("/corrections", json={"ticket_id": "A1", "person": "Daniel", "correct_route": "escalate"}).status_code == 200
    assert c.get("/corrections").json()[0]["correct_route"] == "escalate"
    assert c.post("/corrections", json={"ticket_id": "A1", "person": "D", "correct_route": "maybe"}).status_code == 422
    assert c.post("/corrections", json={"person": "D"}).status_code == 422
