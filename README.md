# CloudServe Support Resolution System — Capstone

Forward Deployed AI Engineering capstone. Status: **discovery and requirements complete (v1 drafts); build not started.**

## What this will be
A pipeline that ingests support tickets from four channels, classifies intent and urgency with calibrated confidence, retrieves from CloudServe's 29 reviewed KB articles, and either sends a cited, guardrailed answer or escalates with a context packet. Every decision is logged. See `docs/workbooks/` for the evidence and requirements behind it.

## Layout
| Path | Contents |
|---|---|
| `docs/workbooks/` | Stage 1–5 workbooks (Markdown source; .docx copies in the submission folder) |
| `scripts/discovery_stats.py` | Reproduces every Stage 1 figure: `python3 -I scripts/discovery_stats.py <path>/development_tickets.json` |
| `scripts/discovery_stats_extra.py` | Effort split, fluency, urgency, PII/injection scans: args `dev ground_truth validation documentation` |
| `src/`, `evaluation/`, `tests/`, `prompts/` | Build skeleton (week two) |

## Setup (to be completed and tested from a clean checkout during the build)
```bash
python3 -m venv .venv && source .venv/bin/activate
python -m pip install -r requirements.txt
cp .env.example .env   # then add your own key; .env is gitignored
```
Note: the template's `MODEL_NAME` (Llama 3.1 8B) is no longer free on OpenRouter as of 30 Nov 2026. Set `MODEL_NAME=google/gemma-4-31b-it:free` (or another `:free` model) in your own `.env`.
Datasets are not committed. Point the tools at your copy of the capstone pack's `05_Datasets` folder.

## Planned commands (Build Spec A9/A12)
```bash
python -m evaluation.harness --input <tickets.json> --output evaluation/results/
python -m pytest tests/ -v
```

## Attribution
Discovery scripts and workbook drafts were produced with AI assistance (Claude); declared in the report.
