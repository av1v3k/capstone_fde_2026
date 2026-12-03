"""Fixtures use a two-article corpus and a tiny classifier, so tests run without the capstone datasets or an API key."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from src import classify
from src.classify import Classifier
from src.retrieve import Retriever

FIX = Path(__file__).parent / "fixtures"

TRAIN = [
    ("I cannot log in, it says invalid credentials", "authentication_failure", "high", "auto_respond"),
    ("login keeps failing with wrong password error", "authentication_failure", "high", "auto_respond"),
    ("my account is locked after failed sign in attempts", "authentication_failure", "medium", "auto_respond"),
    ("why is my invoice higher this month", "billing_query", "low", "auto_respond"),
    ("there are charges on my bill I do not understand", "billing_query", "medium", "auto_respond"),
    ("please explain the usage breakdown on the invoice", "billing_query", "low", "auto_respond"),
    ("someone accessed our account without permission", "security_incident", "high", "escalate"),
    ("we think an API key was leaked publicly", "security_incident", "high", "escalate"),
    ("suspicious logins from an unknown country", "security_incident", "medium", "escalate"),
]


@pytest.fixture(scope="session")
def retriever(tmp_path_factory) -> Retriever:
    return Retriever(docs_path=FIX / "docs.json", chroma_path=tmp_path_factory.mktemp("chroma"), strategy="whole")


@pytest.fixture(scope="session")
def classifier() -> Classifier:
    texts, intents, urg, routes = zip(*(TRAIN * 2))
    return Classifier(models=classify.fit(list(texts), list(intents), list(urg), list(routes)))


class FakeLLM:
    """Stands in for the model provider. `replies` maps a prompt id to the JSON the model would return."""

    def __init__(self, replies: dict | None = None, fail: bool = False):
        self.replies, self.fail, self.calls = replies or {}, fail, []
        self.stats = {"calls": 0}

    def complete_json(self, system, user, prompt_version):
        from src.llm import LLMResult, ProviderUnavailable
        self.calls.append(prompt_version)
        self.stats["calls"] += 1
        if self.fail:
            raise ProviderUnavailable("fake outage")
        data = self.replies.get(prompt_version.split()[0])
        if data is None:
            data = {"summary": "s", "customer_goal": "g", "already_known": [], "uncertainty": "u", "suggested_next_step": "n"}
        return LLMResult(data, "fake-model", False, 0.0, prompt_version)


GOOD_AUTH_ANSWER = {
    "answer": "A locked account unlocks automatically after thirty minutes. Clear cookies and sign in again.",
    "citations": [{"claim": "Wait thirty minutes for a locked account to unlock", "doc_id": "DOC-T-AUTH"},
                  {"claim": "Clear cookies and sign in again", "doc_id": "DOC-T-AUTH"}],
    "unsure": False, "unsure_reason": "",
}


@pytest.fixture
def fake_llm():
    return FakeLLM({"PR-01": GOOD_AUTH_ANSWER})


@pytest.fixture(autouse=True)
def _low_route_threshold(monkeypatch, tmp_path):
    from src import config
    monkeypatch.setattr(config, "KILL_SWITCH_FILE", tmp_path / "AUTO_RESPOND_OFF")
    monkeypatch.setenv("REVIEW_MODE", "off")
    # The tiny fixture classifier is not calibrated like the real one; tests set thresholds explicitly.
    monkeypatch.setenv("ROUTE_THRESHOLD", "0.5")
    monkeypatch.setenv("AUTO_RESPOND_ENABLED", "true")


@pytest.fixture
def raw_tickets() -> list[dict]:
    return json.loads((FIX / "tickets.json").read_text())
