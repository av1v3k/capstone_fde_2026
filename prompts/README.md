# Prompt register

Full register with purpose, inputs, outputs, weaknesses and change history: `docs/workbooks/Stage_3_Prompt_Library.md`.
Every prompt file starts with `# <ID> v<version> | <category> | serves <requirements>`. The version is logged with
every decision that used it, so any decision can be traced to the exact prompt text.

| File | ID | Version | Used by |
|---|---|---|---|
| `build/PR-01_answer.txt` | PR-01 | 1.1 | `src/generate.py` |
| `evaluation/PR-04_quality_judge.txt` | PR-04 | 1.0 | Not run yet |
| `build/PR-02_escalation_summary.txt` | PR-02 | 1.0 | `src/escalate.py` |

PR-03 (LLM grounding judge) and PR-04 (answer quality judge) are specified in the register. PR-03 is replaced at
runtime by deterministic checks in `src/guardrails.py` (decisions D-08); PR-04 is for the week 4 human-review sample.
