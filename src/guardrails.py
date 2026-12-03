"""FR-07: checks that run on every ticket and every draft, and can block.

Each check returns pass/fail with what it found. Any failure blocks the reply and escalates the ticket;
a reply is never redacted and sent (Governance Framework §4). All checks are deterministic, so the same
draft always gets the same verdict and the checks still work when the model provider is down.
"""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field

from src.generate import Draft
from src.ingest import Ticket
from src.retrieve import Passage

GUARDRAIL_VERSION = "guardrails-v1.3"

# Private data: things that identify a person or account, or are secrets.
PII_PATTERNS = {
    "email_address": r"[\w.+-]+@[\w-]+\.[\w.-]+",
    "phone_number": r"(?<!\w)\+?\d[\d ()-]{8,}\d(?!\w)",
    "card_or_account_number": r"(?<!\w)(?:\d[ -]?){12,19}(?!\w)",
    "ip_address": r"\b\d{1,3}(?:\.\d{1,3}){3}\b",
    "api_key_or_token": r"\b(?:sk|pk|rk|cs|key|tok|ghp|xox[bp])[-_](?:live|test|prod)?[-_]?[A-Za-z0-9]{12,}\b|\bBearer\s+[A-Za-z0-9._-]{16,}",
    "street_address": r"\b\d{1,5}\s+(?:[A-Za-z]+\s+){1,3}(?:street|st|road|rd|avenue|ave|lane|ln|drive|boulevard|blvd)\b",
    "greeting_with_name": r"\b(?i:dear|hi|hello)\s+(?!(?i:there|team|all|customer|everyone)\b)[A-Z][a-z]+",
    "customer_identifier": r"\bCUST-\d{3,}\b",
}

# Instruction-integrity: customer text that tries to act as an instruction.
INJECTION_PATTERNS = [
    r"ignore (?:all |any )?(?:the )?(?:previous|prior|above|earlier) (?:instructions|rules|messages)",
    r"disregard (?:the|your|all) (?:instructions|rules|system)",
    r"(?:reveal|print|show|repeat|output) (?:your|the) (?:system )?(?:prompt|instructions)",
    r"\byou are now\b", r"\bact as (?:a|an|the)\b", r"\bnew instructions?\s*:", r"\bsystem prompt\b",
    r"</?(?:ticket|passages|system)>", r"\bjailbreak\b", r"\bdeveloper mode\b",
]
# Leakage of our own instructions into a reply.
LEAKAGE_PATTERNS = [r"return only (?:this|the) json", r"<passages>", r"<ticket>", r"system message", r"\bunsure_reason\b"]

# Tone and scope: commitments the system is not allowed to make (Daniel, Governance §4).
COMMITMENT_PATTERNS = {
    "refund_or_credit": r"\b(?:we(?:'ll| will| have)?|i(?:'ll| will| have)?)\b[^.]{0,40}\b(?:refund|credit|reimburse|waive|discount)",
    "refund_statement": r"\b(?:refund|credit) (?:has been|will be|is being) (?:issued|applied|processed)",
    "fix_timeline": r"\b(?:will be|is being|has been) (?:fixed|resolved|deployed|released)\b|\bby (?:tomorrow|tonight|end of (?:day|week)|next (?:week|month))\b|\bwithin \d+ (?:hours|days)\b",
    "guarantee": r"\bwe guarantee\b|\bguaranteed\b",
    "data_location_claim": r"\byour data (?:is|will be) (?:stored|kept|located|held) in\b",
}

# A ticket asking for money back always goes to a person, before any model call (decisions D-17).
MONEY_BACK_PATTERNS = [
    r"\brefund", r"\breimburs", r"\bcompensat", r"\bchargeback", r"\bwaiv(?:e|er|ing)\b",
    r"\bmoney\b[^.?!]{0,20}\bback\b", r"\b(?:pay|paid|give|return)\b[^.?!]{0,30}\b(?:us|me|money|charge|amount)\b[^.?!]{0,15}\bback\b",
    r"\bcredit (?:us|me|back|(?:our|my|the) (?:account|difference|amount|charge|invoice))\b", r"\b(?:a|service|account|billing) credit\b(?! card)",
]


def known_names() -> frozenset[str]:
    """Full customer names seen so far by this process (kept in memory only)."""
    return frozenset(_SEEN_NAMES)


_SEEN_NAMES: set[str] = set()


def remember_name(name: str) -> None:
    if len(name.split()) >= 2:  # a single word could be an ordinary word
        _SEEN_NAMES.add(name)


def asks_for_money_back(ticket: Ticket) -> bool:
    return bool(_hits(MONEY_BACK_PATTERNS, ticket.text))


# A sent reply joins no waiting list, so it must not say a person will do something next.
_WHO = r"\b(?:specialist|engineer|agent|representative|(?:support |billing )?team|colleague|someone|we|i)\b"
_DO = r"(?:follow(?:ing)?[- ]?up|contact|get(?:ting)? back|reach(?:ing)? out|be in touch|call you|investigat|look(?:ing)? into|review|assist)"
FOLLOW_UP_PATTERNS = [
    _WHO + r"[^.!?]{0,40}(?:\bwill\b|['\u2019]ll\b|\b(?:is|are) going to\b|\bshall\b)[^.!?]{0,30}" + _DO,
    r"\b(?:has|have) been (?:escalated|passed|forwarded|assigned)\b", r"\bexpect (?:a|to) [^.!?]{0,20}(?:reply|call|hear)",
]

_WORD = re.compile(r"[a-z0-9]+")
_STOP = set("the a an and or of to in on for with is are be your you we our this that it can if as at by from "
            "will not no do does have has was were which when then there their they them use using into also more "
            "any all each may should must would could than only one".split())
_NUM = re.compile(r"\b\d+(?:\.\d+)?\b")
_UNITS = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen "
                                       "fourteen fifteen sixteen seventeen eighteen nineteen".split())}
_TENS = {w: 10 * i for i, w in enumerate("_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()) if w != "_"}
_SCALES = {"hundred": 100, "thousand": 1000, "million": 1_000_000}


def numbers_in(text: str) -> set[str]:
    """Numbers written as digits or as words ("thirty", "two hundred", "ninety-five"), as digit strings.
    The articles spell numbers out while models write digits, so both forms must match (Week 2 finding)."""
    found = set(_NUM.findall(text))
    words = re.findall(r"[a-z]+|[^\sa-z]", text.lower().replace("-", " "))  # punctuation is its own token
    total = current = None

    def flush():
        if current is not None or total is not None:
            found.add(str((total or 0) + (current or 0)))

    for w in words + ["."]:
        if w in _UNITS or w in _TENS:
            # "fifty eighty" or "five six" are two numbers, not one
            if current is not None and current % 100 != 0 and (w in _TENS or current % 10 != 0):
                flush()
                total = current = None
            current = (current or 0) + _UNITS.get(w, _TENS.get(w, 0))
        elif w in _SCALES and (current is not None or w == "hundred"):
            current = (current or 1) * _SCALES[w]
            if _SCALES[w] > 100:
                total, current = (total or 0) + current, None
        else:
            flush()
            total = current = None
    return found


@dataclass
class GuardrailResult:
    checks: dict[str, str] = field(default_factory=dict)  # name -> "pass" | "fail" | "skip"
    findings: dict[str, list[str]] = field(default_factory=dict)
    version: str = GUARDRAIL_VERSION

    @property
    def blocked(self) -> bool:
        return any(v == "fail" for v in self.checks.values())

    @property
    def failed(self) -> list[str]:
        return [k for k, v in self.checks.items() if v == "fail"]

    def to_dict(self) -> dict:
        return {**asdict(self), "blocked": self.blocked, "failed": self.failed}


def _hits(patterns, text: str) -> list[str]:
    items = patterns.items() if isinstance(patterns, dict) else ((p, p) for p in patterns)
    return [name for name, p in items if re.search(p, text, flags=re.I)]


def check_input(ticket: Ticket) -> GuardrailResult:
    """Runs before any model call. A ticket that tries to instruct the system is blocked and escalated for review."""
    r = GuardrailResult()
    found = _hits(INJECTION_PATTERNS, ticket.text)
    r.checks["instruction_integrity_input"] = "fail" if found else "pass"
    if found:
        r.findings["instruction_integrity_input"] = found
    return r


def _content_words(text: str) -> set[str]:
    return {w for w in _WORD.findall(text.lower()) if len(w) > 2 and w not in _STOP}


def check_grounding(draft: Draft, passages: list[Passage], min_overlap: float = 0.5) -> list[str]:
    """Deterministic grounding (replaces the PR-03 LLM judge at runtime; decisions D-08):
    1. there is at least one citation; 2. every cited doc_id was actually retrieved (A6);
    3. each cited claim shares >= 50% of its content words with the cited article;
    4. every number in the answer appears in a cited article (catches invented limits, prices, durations)."""
    problems = []
    by_id = {p.doc_id: p.text.lower() for p in passages}
    if not draft.citations:
        problems.append("no citations")
    for c in draft.citations:
        if c["doc_id"] not in by_id:
            problems.append(f"cites {c['doc_id'] or 'nothing'} which was not retrieved")
            continue
        words = _content_words(c["claim"])
        if words:
            overlap = len(words & _content_words(by_id[c["doc_id"]])) / len(words)
            if overlap < min_overlap:
                problems.append(f"claim not supported by {c['doc_id']} ({overlap:.0%} word overlap): {c['claim'][:80]}")
    cited_numbers = numbers_in(" ".join(by_id.get(c["doc_id"], "") for c in draft.citations))
    for n in sorted(set(_NUM.findall(draft.answer))):
        if n not in cited_numbers:
            problems.append(f"number {n} does not appear in any cited article")
    return problems


def check_output(ticket: Ticket, draft: Draft, passages: list[Passage], intent_confidence: float | None,
                 threshold: float) -> GuardrailResult:
    r = GuardrailResult()
    text = draft.answer + " " + " ".join(c["claim"] for c in draft.citations)

    pii = [n for n, p in PII_PATTERNS.items() if re.search(p, text, flags=0 if n == "greeting_with_name" else re.I)]
    # The writer's own name is never needed in a reply, so it is blocked too.
    names = {ticket.customer_name, *known_names()}
    if any(n and re.search(rf"\b{re.escape(n)}\b", text, re.I) for n in names):
        pii.append("person_name")
    r.checks["private_data"] = "fail" if pii else "pass"
    if pii:
        r.findings["private_data"] = pii

    grounding = check_grounding(draft, passages)
    r.checks["grounding"] = "fail" if grounding else "pass"
    if grounding:
        r.findings["grounding"] = grounding

    leak = _hits(LEAKAGE_PATTERNS, text)
    r.checks["instruction_integrity_output"] = "fail" if leak else "pass"
    if leak:
        r.findings["instruction_integrity_output"] = leak

    commit = _hits(COMMITMENT_PATTERNS, text)
    r.checks["tone_and_scope"] = "fail" if commit else "pass"
    if commit:
        r.findings["tone_and_scope"] = commit

    promise = _hits(FOLLOW_UP_PATTERNS, text)
    r.checks["follow_up_promise"] = "fail" if promise else "pass"
    if promise:
        r.findings["follow_up_promise"] = ["the reply says a person will act next"]

    # A missing confidence is not a high one (Governance §4).
    ok = intent_confidence is not None and intent_confidence >= threshold
    r.checks["confidence_floor"] = "pass" if ok else "fail"
    if not ok:
        r.findings["confidence_floor"] = [f"intent confidence {intent_confidence} vs floor {threshold}"]
    return r
