"""Central configuration. Values come from .env (see .env.example); nothing secret is hard-coded."""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).resolve().parent.parent

# Where the capstone datasets live. Point this at the pack's 05_Datasets folder.
DATA_DIR = Path(os.getenv("DATA_DIR", ROOT / "data")).expanduser()
DOCS_PATH = Path(os.getenv("DOCS_PATH", DATA_DIR / "documentation.json")).expanduser()
DEV_TICKETS_PATH = Path(os.getenv("DEV_TICKETS_PATH", DATA_DIR / "development_tickets.json")).expanduser()

STORAGE_DIR = Path(os.getenv("STORAGE_DIR", ROOT / "storage")).expanduser()
CHROMA_PATH = Path(os.getenv("CHROMA_PATH", STORAGE_DIR / "chroma")).expanduser()
MODEL_DIR = Path(os.getenv("MODEL_DIR", STORAGE_DIR / "models")).expanduser()

EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
RETRIEVAL_TOP_K = int(os.getenv("RETRIEVAL_TOP_K", "5"))
# Meaning plus exact words, as in Project Brief figure 4. false = meaning only.
HYBRID_SEARCH = os.getenv("HYBRID_SEARCH", "true").strip().lower() in {"1", "true", "yes", "on"}
# "whole" chosen over "section" and "chars": best hit@3 and smallest fluent/non-fluent gap (docs/decisions.md)
RETRIEVAL_STRATEGY = os.getenv("RETRIEVAL_STRATEGY", "whole")
# Minimum cosine similarity for a passage to count as relevant. Chosen from dev data
# by scripts/compare_chunking.py; see docs/decisions.md.
RETRIEVAL_MIN_SCORE = float(os.getenv("RETRIEVAL_MIN_SCORE", "0.30"))
# Intent confidence below this always escalates. 0.80 is the bottom of the calibrated band (docs/classifier_report.md).
INTENT_CONFIDENCE_FLOOR = float(os.getenv("CONFIDENCE_THRESHOLD", "0.80"))
CONFIDENCE_THRESHOLD = INTENT_CONFIDENCE_FLOOR  # name used in .env.example


def route_threshold() -> float:
    """P(auto) threshold. Chosen from development data by scripts/train_classifier.py; env var overrides."""
    if os.getenv("ROUTE_THRESHOLD"):
        return float(os.environ["ROUTE_THRESHOLD"])
    path = MODEL_DIR / "thresholds.json"
    if path.exists():
        import json
        return float(json.loads(path.read_text())["route_p_auto"])
    return 0.5


# Kill switch (Governance §5). Two ways to stop automatic replies:
#   1. create the file storage/AUTO_RESPOND_OFF: checked on every ticket, so a RUNNING API stops at once;
#   2. AUTO_RESPOND_ENABLED=false: read from the environment, so a running API must be restarted to see it.
KILL_SWITCH_FILE = STORAGE_DIR / "AUTO_RESPOND_OFF"


def auto_respond_enabled() -> bool:
    if KILL_SWITCH_FILE.exists():
        return False
    return os.getenv("AUTO_RESPOND_ENABLED", "true").strip().lower() not in {"0", "false", "no", "off"}


# Model providers (both OpenAI-compatible; both named in Project Brief §09). Decision D-11.
OPENROUTER_URL = os.getenv("OPENROUTER_URL", "https://openrouter.ai/api/v1/chat/completions")
PROVIDERS = {
    "groq": {"url": "https://api.groq.com/openai/v1/chat/completions", "key_env": "GROQ_API_KEY",
             "min_interval_s": float(os.getenv("GROQ_MIN_INTERVAL_S", "0")),
             "tokens_per_minute": int(os.getenv("GROQ_TOKENS_PER_MINUTE", "8000")),  # free tier, per model
             "extra": {"seed": 7}},
    "openrouter": {"url": OPENROUTER_URL, "key_env": "OPENROUTER_API_KEY",
                   "min_interval_s": float(os.getenv("LLM_MIN_INTERVAL_S", "3.0")),  # ~20 requests/minute, 50/day
                   # JSON-capable routes only; keep thinking models from spending the token budget
                   "extra": {"provider": {"require_parameters": True}, "reasoning": {"exclude": True}}},
}
# Person-approval mode: REVIEW_MODE=all sends every draft to a person to approve; nothing goes out automatically.
# Any value other than off counts as on, so a typing mistake cannot switch approval off.
REVIEW_ALL_FILE = STORAGE_DIR / "REVIEW_ALL"  # created by the control page; same as REVIEW_MODE=all


def review_mode() -> str:
    if REVIEW_ALL_FILE.exists():
        return "all"
    return os.getenv("REVIEW_MODE", "off").strip().lower()


# Ordered "provider:model" chain. The first entries are tried first; later ones are fallbacks.
_DEFAULT_CHAIN = ("groq:openai/gpt-oss-120b,groq:qwen/qwen3.8-27b,openrouter:google/gemma-4-31b-it:free,openrouter:openrouter/free"
                  if os.getenv("GROQ_API_KEY") else "openrouter:google/gemma-4-31b-it:free,openrouter:openrouter/free")
LLM_MODELS = [m.strip() for m in os.getenv("LLM_MODELS", _DEFAULT_CHAIN).split(",") if m.strip()]
MODEL_NAME, MODEL_FALLBACK = LLM_MODELS[0], ", ".join(LLM_MODELS[1:])  # for reports
LLM_TIMEOUT_S = float(os.getenv("LLM_TIMEOUT_S", "45"))
LLM_MAX_RETRIES = int(os.getenv("LLM_MAX_RETRIES", "3"))
LLM_MIN_INTERVAL_S = float(os.getenv("LLM_MIN_INTERVAL_S", "3.0"))  # free tier ~20 requests/minute
LLM_CACHE_DIR = Path(os.getenv("LLM_CACHE_DIR", STORAGE_DIR / "llm_cache")).expanduser()
ESCALATION_SUMMARY_LLM = os.getenv("ESCALATION_SUMMARY_LLM", "true" if os.getenv("GROQ_API_KEY") else "false").strip().lower() in {"1", "true", "yes", "on"}
DATABASE_PATH = Path(os.getenv("DATABASE_URL", f"sqlite:///{STORAGE_DIR / 'decisions.db'}").replace("sqlite:///", "")).expanduser()

CHANNELS = ("email", "chat", "docs_comment", "forum")

# Intents that must never be answered automatically (dataset labels + Daniel's interview).
MUST_NOT_AUTO_INTENTS = frozenset(
    {"security_incident", "compliance_request", "feature_request", "unclear_request"}
)
