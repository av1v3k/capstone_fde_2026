"""Loads versioned prompt files from prompts/build. Prompts are design artefacts, not strings in code."""
from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache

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

    def render(self, **values: str) -> str:
        out = self.user_template
        for k, v in values.items():
            out = out.replace("{" + k + "}", v)
        return out


@lru_cache(maxsize=None)
def load(name: str) -> Prompt:
    text = (ROOT / "prompts" / "build" / name).read_text(encoding="utf-8")
    m = re.match(r"# (PR-\d+) v([\d.]+)", text)
    system = text.split("### SYSTEM", 1)[1].split("### USER", 1)[0].strip()
    user = text.split("### USER", 1)[1].strip()
    return Prompt(m.group(1), m.group(2), system, user)
