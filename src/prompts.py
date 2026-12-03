"""Loads versioned prompt files from prompts/build. Prompts are design artefacts, not strings in code."""
from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableLambda

from src.config import ROOT


@dataclass(frozen=True)
class Prompt:
    id: str
    version: str
    system: str
    user_template: str

    @property
    def label(self) -> str:
        return f"{self.id} v{self.version}"

    def template(self) -> ChatPromptTemplate:
        # Triple braces insert customer text exactly as written; it is never read as part of the template.
        user = re.sub(r"\{(\w+)\}", r"{{{\1}}}", self.user_template)
        return ChatPromptTemplate.from_messages([("system", self.system), ("human", user)], template_format="mustache")

    def render(self, **values: str) -> str:
        return self.template().invoke(values).to_messages()[1].content

    def chain(self, llm):
        """LangChain chain: prompt -> model. Retries, fallback, saved answers and JSON checks live in the client."""
        def call(prompt):
            system, user = prompt.to_messages()
            return llm.complete_json(system.content, user.content, self.label)
        return self.template() | RunnableLambda(call)


@lru_cache(maxsize=None)
def load(name: str) -> Prompt:
    text = (ROOT / "prompts" / "build" / name).read_text(encoding="utf-8")
    m = re.match(r"# (PR-\d+) v([\d.]+)", text)
    system = text.split("### SYSTEM", 1)[1].split("### USER", 1)[0].strip()
    user = text.split("### USER", 1)[1].strip()
    return Prompt(m.group(1), m.group(2), system, user)
