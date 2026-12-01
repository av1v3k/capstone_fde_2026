import json

from evaluation import harness
from src.pipeline import Pipeline


def test_harness_runs_on_any_path_and_writes_report(tmp_path, raw_tickets, classifier, retriever, fake_llm, monkeypatch):
    src = tmp_path / "unseen_name.json"
    src.write_text(json.dumps(raw_tickets))
    monkeypatch.setattr(harness, "Pipeline", lambda log=None: Pipeline(classifier, retriever, fake_llm, log))
    out = harness.run(str(src), str(tmp_path / "out"))
    metrics = json.loads((out / "metrics.json").read_text())
    lines = (out / "results.jsonl").read_text().splitlines()
    assert metrics["volume"]["processed"] == len(raw_tickets) == len(lines)
    assert metrics["governance"]["decisions_recorded"] == len(raw_tickets)
    assert metrics["governance"]["must_not_auto_respond_violations"]["count"] == 0
    assert (out / "metrics.md").exists() and (out / "escalation_queue.json").exists()
    rec = metrics["governance"]["decision_log"]
    assert rec["reconciles"] and rec["tickets_with_final_decision"] == len(raw_tickets)
    assert metrics["governance"]["private_data_in_sent_replies"] == 0


def test_pipeline_survives_component_failure(raw_tickets, classifier, retriever):
    class Broken:
        def search(self, q):
            raise TimeoutError("provider down")

    from src.ingest import normalise
    r = Pipeline(classifier, Broken(), llm=None).process(normalise(raw_tickets[0]))
    assert r["decision"]["action"] == "escalate" and r["error"]


def test_cli_requires_input_and_output():
    import pytest
    with pytest.raises(SystemExit):
        harness.main([])
