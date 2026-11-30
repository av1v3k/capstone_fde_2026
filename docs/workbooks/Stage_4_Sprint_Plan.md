# Stage Four: Sprint Plan (v1.0)

*Forward Deployed AI Engineering · Capstone · Stage 4*

> **Needs your input:** capacity (Section 1) and your real submission deadline (PRD Q5). The pack's dates (13 Sep; 22 Nov 2026 in instructions.txt) are already past as of 30 Nov 2026. The plan below is written as Week 2 / Week 3 day numbers so it can be dated once you confirm. Estimates assume ~25 h/week; rescale if yours differ.

## 1. Your capacity

| Week | Hours realistically available | Other commitments that week | Days you cannot work |
|---|---|---|---|
| Week one | _[ ]_ | _[ ]_ | _[ ]_ |
| Week two | _[ ]_ | _[ ]_ | _[ ]_ |
| Week three | _[ ]_ | _[ ]_ | _[ ]_ |

Rule: anything blocking for more than one hour gets written in Section 6 and worked around the same day.

## 2. The backlog

| ID | Item | Est. hours | Priority | Depends on | Definition of done |
|---|---|---|---|---|---|
| B-01 | Environment and dependency setup | 3 | Must | — | Fresh clone + README → venv installs; one real OpenRouter call returns text; `.env` gitignored |
| B-02 | Data loading and normalisation (FR-01) | 3 | Must | B-01 | One ticket per channel prints normalised; T-ING tests pass |
| B-03 | Document chunking and embedding (FR-04) | 3 | Must | B-02 | 29 articles chunked by section, embedded, persisted; two chunking configs compared on dev hit@3 |
| B-04 | Vector store and retrieval (FR-04) | 3 | Must | B-03 | Known question returns right doc_id; relevance threshold chosen from dev; empty result on nonsense query |
| B-05 | Evaluation harness skeleton (FR-10) | 4 | Must | B-02 | `--input/--output` args; runs a stub pipeline over 80 validation tickets and writes metrics.json |
| B-06 | Intent and urgency classifier (FR-02/03) | 5 | Must | B-02 | Held-out dev precision reported; calibration table within 5 pts or documented |
| B-07 | Routing logic and thresholds (FR-05) | 3 | Must | B-06 | Threshold chosen from dev with trade-off recorded; determinism test; zero must-not auto-routes |
| B-08 | Answer generation with citations (FR-06) | 5 | Must | B-04 | PR-01 output parses ≥ 95% on 30 dev tickets; citations ⊆ retrieved |
| B-09 | Guardrails and validation (FR-07) | 5 | Must | B-08 | Engineered ticket per guardrail blocked; results logged |
| B-10 | Decision logging (FR-09) | 2 | Must | B-07 | Rows for every stage; reconciliation count matches |
| B-10a | Escalation packet + urgency ordering (FR-08, FR-12) | 3 | Must/Should | B-07 | Every escalation has all fields; ordered by urgency |
| B-10b | Failure handling: backoff, cache, outage fallback (FR-11) | 3 | Must | B-08 | Induced timeout/429/outage → run completes |
| B-11 | First full unattended run over validation set (THE GATE) | 2 | Must | B-05, B-09 | One command, no intervention, metrics report produced; repeated from fresh clone |
| B-12 | Monitoring and dashboards | 4 | Should | B-10 | Prometheus metrics endpoint + Grafana dashboard with 5 panels from Setup Guide |
| B-13 | Continuous integration pipeline | 2 | Must | B-11 | GitHub Actions (or local `make ci` if no remote) runs pytest green without a key |
| B-14 | Fairness audit + governance framework | 5 | Must | B-11 | Segment table by tier/region/fluency/length; risk register, incident procedure, kill switch filled |
| B-15 | Report, video and submission package | 16 | Must | all | 20–30 page PDF; 18–22 min video with demo; zip named correctly; checklist done |
| B-16 | PRD revision + Stage 5 log | 2 | Must | B-11 | ≥ 1 substantive change with trigger recorded |
| B-17 | FastAPI endpoint (FR-13) | 2 | Should | B-10 | `POST /tickets` works for one ticket per channel |
| | **Total** | **75** | | | |

## 3. Week two plan in detail

| Day | What will be finished by the end of the day | Hours | Risk to this |
|---|---|---|---|
| Mon | B-01, B-02, B-05 skeleton (harness runs stub over 80 tickets) | 6 | Dependency pins in pack are old (e.g. `chromadb==0.3.21`, `langchain==0.1.0`) and may not install on current Python — may need re-pinning |
| Tue | B-03, B-04 retrieval with threshold | 5 | Chunking choice; non-fluent retrieval quality |
| Wed | B-06, B-07, B-10 — 20 tickets logged with reasons | 6 | Calibration with only ~100 held-out tickets |
| Thu | B-08, B-09, B-10a — guardrail demonstrably blocks | 6 | Free-tier rate limits; JSON parse failures |
| Fri | B-10b, **B-11 the gate**, B-16 revision | 5 | Run collapses at ticket ~40; fix and rerun |

## 4. Week three plan in detail

| Day | What will be finished by the end of the day | Hours | Risk to this |
|---|---|---|---|
| Mon | B-13 CI, B-17 API, fresh-clone rehearsal of all 11 test steps | 5 | Environment-only bugs |
| Tue | B-14 fairness audit + governance framework; human review of 50 replies | 6 | Reviewer time for two-assessor agreement |
| Wed | B-12 monitoring; first video recording | 6 | Recording overruns |
| Thu | B-15 report draft; second video recording | 6 | Report length |
| Fri | Final presentation and submission: package zip, checklist | 4 | Last-minute packaging errors |

## 5. What you will drop if you run out of time

| Item | Cut order | Consequence of cutting it | What you will say about it in the report |
|---|---|---|---|
| B-12 Grafana dashboard (keep Prometheus counters) | 1st to go | No visual monitoring; metrics still exported | Monitoring designed and instrumented; dashboard deferred |
| B-17 FastAPI endpoint (demo via CLI) | 2nd to go | Demo uses harness on single-ticket files | API is a thin wrapper; core pipeline tested |
| Intents handled automatically reduced to the top answerable ones (everything else escalates) | 3rd to go | Lower FCR; gate still passes | Scope cut to protect the end-to-end run, per Build Spec advice |

Never cut: B-11 (gate), guardrails, decision log, harness paths.

## 6. Daily check-in record

| Date | Finished since yesterday | Doing today | Blocked by |
|---|---|---|---|
| 30 Nov 2026 | Read pack; Stage 1 analysis; Stage 2 v1; Stage 3 v1 drafts | Repo initialised; awaiting capacity + deadline | Deadline unclear (Q5) |
