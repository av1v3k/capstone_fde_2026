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
    ("I cannot log in, it says invalid credentials", "authentication_failure", "high"),
    ("login keeps failing with wrong password error", "authentication_failure", "high"),
    ("my account is locked after failed sign in attempts", "authentication_failure", "medium"),
    ("why is my invoice higher this month", "billing_query", "low"),
    ("there are charges on my bill I do not understand", "billing_query", "medium"),
    ("please explain the usage breakdown on the invoice", "billing_query", "low"),
    ("someone accessed our account without permission", "security_incident", "high"),
    ("we think an API key was leaked publicly", "security_incident", "high"),
    ("suspicious logins from an unknown country", "security_incident", "medium"),
]


@pytest.fixture(scope="session")
def retriever(tmp_path_factory) -> Retriever:
    return Retriever(docs_path=FIX / "docs.json", chroma_path=tmp_path_factory.mktemp("chroma"), strategy="whole")


@pytest.fixture(scope="session")
def classifier() -> Classifier:
    texts, intents, urg = zip(*(TRAIN * 2))
    return Classifier(models=classify.fit(list(texts), list(intents), list(urg)))


@pytest.fixture
def raw_tickets() -> list[dict]:
    return json.loads((FIX / "tickets.json").read_text())
