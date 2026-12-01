"""Model provider client (OpenRouter, OpenAI-compatible) with the failure handling A11 asks for.

- timeout on every call; retries with exponential backoff on 429 / 5xx / network errors
- primary model, then fallback model (e.g. openrouter/free) when the primary is rate-limited
- minimum interval between calls to stay inside free-tier rate limits
- on-disk cache keyed by (models, prompt): saves quota and makes reruns reproducible
- circuit breaker: after repeated total failures, stop calling for a cool-down so an outage does not
  stall the whole run; callers get ProviderUnavailable and escalate the ticket instead
The API key is read from the environment and is never logged or written to the cache.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import threading
import time
from dataclasses import dataclass
from pathlib import Path

import requests

from src import config


class ProviderUnavailable(Exception):
    """Raised when no model could answer; the pipeline escalates the ticket."""


class LLMOutputError(Exception):
    """The model answered but not in the required JSON format."""


@dataclass
class LLMResult:
    data: dict
    model: str
    cached: bool
    latency_s: float
    prompt_version: str


def parse_json(text: str) -> dict:
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        raise LLMOutputError("no JSON object in model output")
    try:
        value = json.loads(text[start:end + 1])
    except json.JSONDecodeError as exc:
        raise LLMOutputError(f"invalid JSON: {exc.msg}") from exc
    if not isinstance(value, dict):
        raise LLMOutputError("JSON is not an object")
    return value


class LLMClient:
    def __init__(self, models: list[str] | None = None, cache_dir: Path | None = config.LLM_CACHE_DIR,
                 timeout: float = config.LLM_TIMEOUT_S, max_retries: int = config.LLM_MAX_RETRIES,
                 min_interval: float = config.LLM_MIN_INTERVAL_S, api_key: str | None = None):
        self.models = models or [m for m in (config.MODEL_NAME, config.MODEL_FALLBACK) if m]
        self.cache_dir = Path(cache_dir) if cache_dir else None
        self.timeout, self.max_retries, self.min_interval = timeout, max_retries, min_interval
        self._key = api_key if api_key is not None else os.getenv("OPENROUTER_API_KEY", "").strip()
        self._last_call = 0.0
        self._lock = threading.Lock()
        self._consecutive_failures = 0
        self._open_until = 0.0
        self._model_cooldown: dict[str, float] = {}  # model -> time until which it is skipped after rate limiting
        self.stats = {"calls": 0, "cache_hits": 0, "retries": 0, "fallback_used": 0, "failures": 0}

    def _cache_path(self, system: str, user: str) -> Path | None:
        if not self.cache_dir:
            return None
        h = hashlib.sha256(json.dumps([self.models, system, user]).encode()).hexdigest()[:32]
        return self.cache_dir / f"{h}.json"

    def _post(self, model: str, system: str, user: str) -> str:
        wait = self.min_interval - (time.monotonic() - self._last_call)
        if wait > 0:
            time.sleep(wait)
        self._last_call = time.monotonic()
        self.stats["calls"] += 1
        resp = requests.post(
            config.OPENROUTER_URL,
            headers={"Authorization": f"Bearer {self._key}", "Content-Type": "application/json"},
            # JSON mode; require_parameters makes openrouter/free route only to models that support it;
            # reasoning is excluded so thinking models do not spend the token budget before the answer.
            json={"model": model, "temperature": 0, "max_tokens": 1500, "response_format": {"type": "json_object"},
                  "provider": {"require_parameters": True}, "reasoning": {"exclude": True},
                  "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]},
            timeout=self.timeout,
        )
        if resp.status_code == 429 or resp.status_code >= 500:
            raise requests.HTTPError(f"retryable {resp.status_code}", response=resp)
        resp.raise_for_status()
        body = resp.json()
        if "choices" not in body:
            raise requests.HTTPError(f"no choices in response: {str(body)[:200]}", response=resp)
        return body.get("model", model), body["choices"][0]["message"]["content"] or ""

    def complete_json(self, system: str, user: str, prompt_version: str) -> LLMResult:
        cache = self._cache_path(system, user)
        if cache and cache.exists():
            hit = json.loads(cache.read_text())
            self.stats["cache_hits"] += 1
            return LLMResult(hit["data"], hit["model"], True, 0.0, prompt_version)
        if not self._key or self._key == "your_key_here":
            raise ProviderUnavailable("OPENROUTER_API_KEY is not set")
        with self._lock:
            if time.monotonic() < self._open_until:
                raise ProviderUnavailable("provider marked unavailable after repeated failures (circuit open)")
            start, last_error, unreachable = time.monotonic(), "unknown", True
            for i, model in enumerate(self.models):
                if i < len(self.models) - 1 and time.monotonic() < self._model_cooldown.get(model, 0):
                    continue  # recently rate-limited: go straight to the next model instead of waiting again
                rate_limited = False
                for attempt in range(self.max_retries):
                    try:
                        used_model, text = self._post(model, system, user)
                        data = parse_json(text)
                        self._consecutive_failures = 0
                        if i > 0:
                            self.stats["fallback_used"] += 1
                        if cache:
                            cache.parent.mkdir(parents=True, exist_ok=True)
                            cache.write_text(json.dumps({"model": used_model, "prompt_version": prompt_version, "data": data}))
                        return LLMResult(data, used_model, False, round(time.monotonic() - start, 3), prompt_version)
                    except LLMOutputError as exc:  # answered, but badly: one retry, then try the next model
                        last_error, unreachable = str(exc), False
                        if attempt >= 1:
                            break
                    except (requests.RequestException, ValueError) as exc:
                        last_error = f"{type(exc).__name__}: {str(exc)[:120]}"
                        status = getattr(getattr(exc, "response", None), "status_code", None)
                        rate_limited = status == 429
                        if status in (400, 401, 403, 404):  # not retryable with this model
                            break
                    self.stats["retries"] += 1
                    time.sleep(min(2 ** attempt, 8))
                if rate_limited:
                    self._model_cooldown[model] = time.monotonic() + 120
            self.stats["failures"] += 1
            # Only an unreachable provider counts towards the circuit breaker; a model that answered in the
            # wrong format is a per-ticket problem and must not switch drafting off for every later ticket.
            if unreachable:
                self._consecutive_failures += 1
                if self._consecutive_failures >= 3:
                    self._open_until = time.monotonic() + 60
        raise ProviderUnavailable(f"all models failed; last error: {last_error}")
