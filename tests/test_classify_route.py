from src.classify import Classification
from src.ingest import normalise
from src.retrieve import Passage
from src.route import pre_route as route


def test_classification_has_confidence_and_alternatives(classifier):
    c = classifier.predict(normalise({"ticket_id": "A", "channel": "email", "body": "cannot log in, invalid credentials"}))
    assert 0.0 <= c.intent_confidence <= 1.0 and 0.0 <= c.urgency_confidence <= 1.0
    assert c.intent == "authentication_failure" and c.alternatives[0]["intent"] == c.intent


def test_invalid_ticket_gets_fallback(classifier):
    c = classifier.predict(normalise({"ticket_id": "E", "channel": "email", "body": ""}))
    assert c.fallback and c.intent == "unclear_request" and c.intent_confidence == 0.0


def _p():
    return [Passage("DOC-T-AUTH", "DOC-T-AUTH#all", "t", "all", "x", 0.6)]


def test_must_not_intent_always_escalates():
    t = normalise({"ticket_id": "S", "channel": "email", "body": "account compromised"})
    d = route(t, Classification("security_incident", 0.99, "high", 0.9), _p())
    assert d.action == "escalate" and "always goes to a person" in d.reason


def test_low_confidence_or_no_passages_escalates():
    t = normalise({"ticket_id": "L", "channel": "email", "body": "x"})
    assert route(t, Classification("billing_query", 0.5, "low", 0.9, p_auto=0.9), _p()).action == "escalate"
    assert route(t, Classification("billing_query", 0.95, "low", 0.9, p_auto=0.9), []).action == "escalate"


def test_low_p_auto_escalates_and_high_passes():
    t = normalise({"ticket_id": "P", "channel": "email", "body": "x"})
    assert route(t, Classification("billing_query", 0.95, "low", 0.9, p_auto=0.3), _p(), threshold=0.65).action == "escalate"
    assert route(t, Classification("billing_query", 0.95, "low", 0.9, p_auto=0.8), _p(), threshold=0.65).action == "auto_respond"


def test_kill_switch_escalates_everything(monkeypatch):
    monkeypatch.setenv("AUTO_RESPOND_ENABLED", "false")
    t = normalise({"ticket_id": "K", "channel": "email", "body": "x"})
    d = route(t, Classification("billing_query", 0.99, "low", 0.9, p_auto=0.99), _p(), threshold=0.5)
    assert d.action == "escalate" and "kill switch" in d.reason


def test_routing_is_deterministic(classifier, retriever):
    t = normalise({"ticket_id": "D", "channel": "chat", "body": "why is my invoice higher this month"})
    runs = [route(t, classifier.predict(t), retriever.search(t.text)).to_dict() for _ in range(3)]
    assert runs[0] == runs[1] == runs[2]
