"""FR-06: draft a reply from the retrieved articles only, with a citation for every claim."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field

from src import prompts
from src.ingest import Ticket
from src.llm import LLMClient
from src.retrieve import Passage

MAX_PASSAGES = 3  # whole articles are ~1,100 characters; three keep the prompt small for free-tier models


@dataclass
class Draft:
    answer: str
    citations: list[dict] = field(default_factory=list)
    unsure: bool = False
    unsure_reason: str = ""
    model: str = ""
    prompt_version: str = ""
    cached: bool = False
    wait_s: float = 0.0

    def to_dict(self) -> dict:
        return asdict(self)


def generate(ticket: Ticket, intent: str, passages: list[Passage], llm: LLMClient) -> Draft:
    """Raises ProviderUnavailable if no model answers; the caller escalates."""
    p = prompts.load("PR-01_answer.txt")
    block = "\n\n".join(f"[{x.doc_id}] {x.title}\n{x.text}" for x in passages[:MAX_PASSAGES])
    # Customer text is placed only inside <ticket>; closing tags inside it are neutralised so it cannot break out.
    safe_ticket = ticket.text.replace("</ticket>", "</ ticket>").replace("<passages>", "< passages>")
    res = llm.complete_json(p.system, p.render(passages=block, intent=intent, ticket=safe_ticket), p.label)
    d = res.data
    cits = [c for c in d.get("citations") or [] if isinstance(c, dict)]
    return Draft(
        answer=str(d.get("answer") or "").strip(),
        citations=[{"claim": str(c.get("claim", "")), "doc_id": str(c.get("doc_id", "")).strip("[] ")} for c in cits],
        unsure=bool(d.get("unsure")),
        unsure_reason=str(d.get("unsure_reason") or ""),
        model=res.model, prompt_version=p.label, cached=res.cached, wait_s=res.wait_s,
    )


def final_reply(draft: Draft, passages: list[Passage]) -> str:
    """The text a customer would receive: the answer, its sources, and a plain statement that it was automated (Ravi)."""
    titles = {p.doc_id: p.title for p in passages}
    cited = list(dict.fromkeys(c["doc_id"] for c in draft.citations if c["doc_id"] in titles))
    sources = "\n".join(f"- {titles[d]} ({d})" for d in cited)
    return (f"{draft.answer}\n\nSources:\n{sources}\n\n"
            "This reply was drafted automatically from CloudServe's help articles. "
            "If it does not solve the problem, reply to this message and a member of the support team will pick it up.")
