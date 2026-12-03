import pytest

from src.guardrails import FOLLOW_UP_PATTERNS, _hits, asks_for_money_back
from src.ingest import normalise
from src.pipeline import Pipeline
from tests.conftest import GOOD_AUTH_ANSWER, FakeLLM

AUTH = {"ticket_id": "A1", "channel": "email", "subject": "Cannot log in", "body": "I cannot log in, it says invalid credentials"}


@pytest.mark.parametrize("body", [
    "Please refund us", "I want my money back", "Can you reimburse us?", "please give us the amount back",
    "Credit our account", "We would like a service credit", "Please waive this charge",
])
def test_money_back_is_recognised(body):
    assert asks_for_money_back(normalise({"ticket_id": "M", "channel": "email", "body": body}))


@pytest.mark.parametrize("body", [
    "Why is my invoice higher this month?", "How do I update our credit card?", "How do I roll back a release?",
    "We credit the old docs for this", "Please get back to me",
])
def test_ordinary_tickets_are_not(body):
    assert not asks_for_money_back(normalise({"ticket_id": "M", "channel": "email", "body": body}))


def test_money_back_goes_to_a_person_without_drafting(classifier, retriever):
    llm = FakeLLM({"PR-01": GOOD_AUTH_ANSWER})
    r = Pipeline(classifier, retriever, llm).process(normalise({**AUTH, "body": AUTH["body"] + ". Please refund us."}))
    assert r["decision"]["action"] == "escalate" and "money back" in r["decision"]["reason"]
    assert r["reply"] is None and not any(c.startswith("PR-01") for c in llm.calls)


@pytest.mark.parametrize("text", [
    "A specialist will follow up to assist further.", "Our team will contact you.", "We'll get back to you soon.",
    "We’ll look into this.", "Someone from billing will reach out.", "Your ticket has been escalated.",
    "I will investigate.", "An engineer is going to review your case.",
])
def test_follow_up_promise_is_blocked(classifier, retriever, text):
    llm = FakeLLM({"PR-01": {**GOOD_AUTH_ANSWER, "answer": GOOD_AUTH_ANSWER["answer"] + " " + text}})
    r = Pipeline(classifier, retriever, llm).process(normalise(AUTH))
    assert r["decision"]["action"] == "block" and "follow_up_promise" in r["guardrails"]["output"]["failed"]


@pytest.mark.parametrize("text", [
    "Review the usage breakdown.", "Contact support if this continues.", "Investigate recent changes.",
    "Your team can review the audit log.", "We recommend checking the logs.",
])
def test_ordinary_advice_is_allowed(text):
    assert not _hits(FOLLOW_UP_PATTERNS, text)
