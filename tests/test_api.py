from fastapi.testclient import TestClient

from src import api
from src.pipeline import Pipeline


def test_api_handles_one_ticket_per_channel_and_exposes_metrics(classifier, retriever, fake_llm, monkeypatch, raw_tickets):
    monkeypatch.setattr(api, "pipeline", lambda: Pipeline(classifier, retriever, fake_llm))
    client = TestClient(api.app)
    assert client.get("/health").json()["status"] == "ok"
    for raw in raw_tickets[:4]:
        body = client.post("/tickets", json=raw).json()
        assert body["decision"]["action"] in {"auto_respond", "escalate", "block"}
        assert (body["reply"] is None) != (body["escalation_packet"] is None)
    metrics = client.get("/metrics/").text
    assert "tickets_processed_total" in metrics and "response_seconds" in metrics


def test_counters_exist_before_the_first_ticket():
    text = TestClient(api.app).get("/metrics/").text
    assert 'tickets_processed_total{channel="email",outcome="auto_respond"}' in text


def test_demo_page_is_served():
    c = TestClient(api.app)
    assert c.get("/", follow_redirects=False).headers["location"] == "/ui/"
    page = c.get("/ui/")
    assert page.status_code == 200 and '<div id="root">' in page.text
