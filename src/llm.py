"""Model provider client (Groq and OpenRouter, both OpenAI-compatible) with the failure handling A11 asks for.

Models are a chain of "provider:model" entries (config.LLM_MODELS); a provider without a key is skipped.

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
    wait_s: float = 0.0  # time spent waiting for our own rate limit, not for the model


# Part of the cache key: change it whenever request parameters change.
REQUEST_VERSION = "r2"
MAX_TOKENS = 900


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
                 min_interval: float | None = None, api_key: str | None = None):
        self.models = models or list(config.LLM_MODELS)
        self.cache_dir = Path(cache_dir) if cache_dir else None
        self.timeout, self.max_retries, self.min_interval = timeout, max_retries, min_interval
        self._key_override = api_key  # tests pass a key here; otherwise each provider reads its own env var
        self._last_call: dict[str, float] = {}
        self._token_log: dict[str, list] = {}  # model -> [[time, tokens], ...] in the last minute
        self._waited = 0.0
        self._lock = threading.Lock()
        self._consecutive_failures = 0
        self._open_until = 0.0
        self._model_cooldown: dict[str, float] = {}  # model -> time until which it is skipped after rate limiting
        self.stats = {"calls": 0, "cache_hits": 0, "retries": 0, "fallback_used": 0, "failures": 0}

    def _cache_path(self, system: str, user: str) -> Path | None:
        if not self.cache_dir:
            return None
        h = hashlib.sha256(json.dumps([REQUEST_VERSION, self.models, system, user]).encode()).hexdigest()[:32]
        return self.cache_dir / f"{h}.json"

    @staticmethod
    def _split(entry: str) -> tuple[str, str]:
        provider, _, model = entry.partition(":")
        if provider in config.PROVIDERS and model:
            return provider, model
        return "openrouter", entry  # bare model name: OpenRouter

    def _key(self, provider: str) -> str:
        if self._key_override is not None:
            return self._key_override
        return os.getenv(config.PROVIDERS[provider]["key_env"], "").strip()

    def available(self) -> list[str]:
        return [m for m in self.models if self._key(self._split(m)[0]) not in ("", "your_key_here")]

    def _post(self, entry: str, system: str, user: str):
        provider, model = self._split(entry)
        spec = config.PROVIDERS[provider]
        interval = spec["min_interval_s"] if self.min_interval is None else self.min_interval
        wait = interval - (time.monotonic() - self._last_call.get(provider, -1e9))
        entry_log = None
        if spec.get("tokens_per_minute") and self.min_interval is None:
            need = (len(system) + len(user)) // 4 + MAX_TOKENS
            log = self._token_log.setdefault(entry, [])
            while True:  # wait until this request fits in the last minute's allowance
                now = time.monotonic()
                log[:] = [x for x in log if now - x[0] < 60]
                if not log or sum(x[1] for x in log) + need <= spec["tokens_per_minute"]:
                    break
                pause = max(0.05, 60 - (now - log[0][0]))
                time.sleep(pause)
                self._waited += pause
            entry_log = [time.monotonic(), need]
            log.append(entry_log)
        if wait > 0:
            time.sleep(wait)
            self._waited += wait
        self._last_call[provider] = time.monotonic()
        self.stats["calls"] += 1
        resp = requests.post(
            spec["url"],
            headers={"Authorization": f"Bearer {self._key(provider)}", "Content-Type": "application/json"},
            json={"model": model, "temperature": 0, "max_tokens": MAX_TOKENS, "response_format": {"type": "json_object"},
                  **spec["extra"], **({"reasoning_effort": "low"} if "gpt-oss" in model else {}),
                  "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]},
            timeout=self.timeout,
        )
        if resp.status_code == 429 or resp.status_code >= 500:
            retry_after = (getattr(resp, "headers", None) or {}).get("retry-after")
            err = requests.HTTPError(f"retryable {resp.status_code}", response=resp)
            err.retry_after = float(retry_after) if retry_after and str(retry_after).replace(".", "", 1).isdigit() else None
            raise err
        resp.raise_for_status()
        body = resp.json()
        if entry_log and (body.get("usage") or {}).get("total_tokens"):
            entry_log[1] = body["usage"]["total_tokens"]
        if "choices" not in body:
            raise requests.HTTPError(f"no choices in response: {str(body)[:200]}", response=resp)
        return f"{provider}:{body.get('model', model)}", body["choices"][0]["message"]["content"] or ""

    def complete_json(self, system: str, user: str, prompt_version: str) -> LLMResult:
        cache = self._cache_path(system, user)
        if cache and cache.exists():
            hit = json.loads(cache.read_text())
            self.stats["cache_hits"] += 1
            return LLMResult(hit["data"], hit["model"], True, 0.0, prompt_version)
        chain = self.available()
        if not chain:
            raise ProviderUnavailable("no model provider key is set (GROQ_API_KEY or OPENROUTER_API_KEY)")
        with self._lock:
            if time.monotonic() < self._open_until:
                raise ProviderUnavailable("provider marked unavailable after repeated failures (circuit open)")
            self._waited = 0.0
            start, last_error, unreachable = time.monotonic(), "unknown", True
            for i, model in enumerate(chain):
                if i < len(chain) - 1 and time.monotonic() < self._model_cooldown.get(model, 0):
                    continue  # recently rate-limited: go straight to the next model instead of waiting again
                rate_limited, hinted = False, None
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
                        return LLMResult(data, used_model, False, round(time.monotonic() - start, 3), prompt_version,
                                         round(self._waited, 3))
                    except LLMOutputError as exc:  # answered, but badly: one retry, then try the next model
                        last_error, unreachable = str(exc), False
                        if attempt >= 1:
                            break
                    except (requests.RequestException, ValueError) as exc:
                        last_error = f"{type(exc).__name__}: {str(exc)[:120]}"
                        status = getattr(getattr(exc, "response", None), "status_code", None)
                        rate_limited = status == 429
                        hinted = getattr(exc, "retry_after", None)
                        if status in (400, 401, 403, 404):  # not retryable with this model
                            break
                    self.stats["retries"] += 1
                    pause = min(hinted, 20) if rate_limited and hinted else min(2 ** attempt, 8)
                    time.sleep(pause)
                    if rate_limited:
                        self._waited += pause
                if rate_limited:
                    self._model_cooldown[model] = time.monotonic() + 60
            self.stats["failures"] += 1
            # Only an unreachable provider counts towards the circuit breaker; a model that answered in the
            # wrong format is a per-ticket problem and must not switch drafting off for every later ticket.
            if unreachable:
                self._consecutive_failures += 1
                if self._consecutive_failures >= 3:
                    self._open_until = time.monotonic() + 60
        raise ProviderUnavailable(f"all models failed; last error: {last_error}")
