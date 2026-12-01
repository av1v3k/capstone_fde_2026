"""Provider failure handling (A11): retry, fallback model, outage, cache, bad JSON."""
import pytest
import requests

from src import llm as llm_mod
from src.llm import LLMClient, ProviderUnavailable, parse_json


class Resp:
    def __init__(self, status, body):
        self.status_code, self._body = status, body

    def json(self):
        return self._body

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(str(self.status_code), response=self)


def ok(model, text='{"answer": "hi"}'):
    return Resp(200, {"model": model, "choices": [{"message": {"content": text}}]})


@pytest.fixture(autouse=True)
def no_sleep(monkeypatch):
    monkeypatch.setattr(llm_mod.time, "sleep", lambda s: None)


def client(tmp_path=None, **kw):
    return LLMClient(models=["primary", "fallback"], cache_dir=tmp_path, min_interval=0, api_key="test-key", **kw)


def test_rate_limited_primary_falls_back(monkeypatch):
    calls = []

    def post(url, json, **kw):
        calls.append(json["model"])
        return Resp(429, {}) if json["model"] == "primary" else ok("fallback")
    monkeypatch.setattr(llm_mod.requests, "post", post)
    res = client().complete_json("s", "u", "PR-01 v1")
    assert res.model == "openrouter:fallback" and calls.count("primary") == 3


def test_total_outage_raises_provider_unavailable_and_opens_circuit(monkeypatch):
    def post(*a, **k):
        raise requests.ConnectionError("down")
    monkeypatch.setattr(llm_mod.requests, "post", post)
    c = client()
    for _ in range(3):
        with pytest.raises(ProviderUnavailable):
            c.complete_json("s", "u", "v")
    with pytest.raises(ProviderUnavailable, match="circuit"):
        c.complete_json("s", "u", "v")


def test_missing_key_raises_without_calling(monkeypatch):
    monkeypatch.setattr(llm_mod.requests, "post", lambda *a, **k: pytest.fail("should not call"))
    with pytest.raises(ProviderUnavailable):
        LLMClient(models=["m"], cache_dir=None, api_key="").complete_json("s", "u", "v")


def test_cache_makes_second_call_free(monkeypatch, tmp_path):
    n = {"calls": 0}

    def post(*a, **k):
        n["calls"] += 1
        return ok("primary")
    monkeypatch.setattr(llm_mod.requests, "post", post)
    c = client(tmp_path)
    a, b = c.complete_json("s", "u", "v"), c.complete_json("s", "u", "v")
    assert n["calls"] == 1 and b.cached and a.data == b.data


def test_parse_json_handles_fences_and_rejects_garbage():
    assert parse_json('```json\n{"a": 1}\n```') == {"a": 1}
    with pytest.raises(llm_mod.LLMOutputError):
        parse_json("sorry, I cannot help")


def test_rate_limited_primary_is_skipped_for_a_while(monkeypatch):
    calls = []

    def post(url, json, **kw):
        calls.append(json["model"])
        return Resp(429, {}) if json["model"] == "primary" else ok("fallback")
    monkeypatch.setattr(llm_mod.requests, "post", post)
    c = client()
    c.complete_json("s", "u1", "v")
    c.complete_json("s", "u2", "v")
    assert calls.count("primary") == 3  # second call went straight to the fallback


def test_bad_output_does_not_open_circuit(monkeypatch):
    monkeypatch.setattr(llm_mod.requests, "post", lambda *a, **k: ok("primary", "not json at all"))
    c = client()
    for _ in range(4):
        with pytest.raises(ProviderUnavailable, match="all models failed"):
            c.complete_json("s", "u", "v")


def test_provider_without_key_is_skipped(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "")
    monkeypatch.setenv("OPENROUTER_API_KEY", "x")
    seen = []

    def post(url, json, **kw):
        seen.append(url)
        return ok(json["model"])
    monkeypatch.setattr(llm_mod.requests, "post", post)
    c = LLMClient(models=["groq:m1", "openrouter:m2"], cache_dir=None, min_interval=0)
    res = c.complete_json("s", "u", "v")
    assert res.model == "openrouter:m2" and all("openrouter" in u for u in seen)


def test_groq_used_first_when_key_present(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "g")
    monkeypatch.setattr(llm_mod.requests, "post", lambda url, json, **kw: ok(json["model"]))
    res = LLMClient(models=["groq:m1", "openrouter:m2"], cache_dir=None, min_interval=0).complete_json("s", "u", "v")
    assert res.model == "groq:m1"
