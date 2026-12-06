# Stage Four: Sprint Plan (v1.2)

*Forward Deployed AI Engineering · Capstone · Stage 4*

| Field | Value |
|---|---|
| Capacity | **10 hours per week** |
| Time to deadline | **4 weeks** |
| Total budget | **40 hours** (37.5 planned + 2.5 buffer) |
| Already done before Week 1 | Stages 1–3 drafts, environment and dependency setup, smoke test (model call + embeddings) |

> The v1.0 backlog was ~75 hours. With 40 hours, the plan keeps every Must item and the FastAPI endpoint, Prometheus + Grafana monitoring, the LLM escalation summary and a human review sample. Cuts are recorded in Section 5. The gate run falls at the start of Week 3, leaving a full week to act on what it shows before presenting.

## 1. Your capacity

| Week | Hours realistically available | Other commitments that week | Days you cannot work |
|---|---|---|---|
| Week 1 | 10 | _[ ]_ | _[ ]_ |
| Week 2 | 10 | _[ ]_ | _[ ]_ |
| Week 3 | 10 | _[ ]_ | _[ ]_ |
| Week 4 | 10 | _[ ]_ | _[ ]_ |

Rule: anything blocking for more than 30 minutes gets written in Section 6 and worked around in the same session.

## 2. The backlog

| ID | Item | Est. hours | Priority | Depends on | Definition of done |
|---|---|---|---|---|---|
| B-01 | Environment and dependency setup | 0 (done) | Must | — | Python 3.11 venv, re-pinned stack, `scripts/smoke_test.py` returns a model reply |
| B-02 | Data loading and normalisation (FR-01) | 1 | Must | B-01 | One ticket per channel normalises; missing subject and odd characters handled |
| B-03/04 | Section-based chunking, embedding, Chroma retrieval with relevance threshold (FR-04) | 3 | Must | B-02 | Known question returns the right doc_id; threshold set from dev; two chunking configs compared on hit@3 |
| B-05 | Evaluation harness with `--input/--output` and metrics report (FR-10) | 2.5 | Must | B-02 | Runs over 80 validation tickets; writes metrics.json + metrics.md with all required groups incl. fairness and calibration |
| B-06 | Intent/urgency classifier with calibrated confidence (FR-02/03) | 2 | Must | B-02 | Held-out dev precision ≥ 85% or documented; calibration table |
| B-07/10 | Routing with threshold from data + SQLite decision log (FR-05, FR-09) | 2 | Must | B-06 | Determinism test; zero must-not auto-routes; log reconciles with tickets |
| B-08 | Grounded generation with citations, PR-01 (FR-06) | 2.5 | Must | B-04 | PR-01 parses on ≥ 95% of 30 dev tickets; citations ⊆ retrieved |
| B-09 | Guardrails: PII, grounding (citation check + PR-03), injection, commitments, confidence floor (FR-07) | 2.5 | Must | B-08 | Engineered ticket per guardrail is blocked; results logged |
| B-10a | Escalation packet with PR-02 summary + urgency ordering (FR-08, FR-12) | 1.5 | Must/Should | B-07 | Every escalation has all fields; queue sorted by urgency |
| B-10b | Failure handling: timeout, 429 backoff, fallback model, response cache, outage → escalate (FR-11) | 1.5 | Must | B-08 | Each failure induced in tests; run completes |
| B-11 | **THE GATE**: full unattended validation run, then repeat from a fresh clone | 1.5 | Must | B-05, B-09 | One command, no intervention, metrics report produced |
| B-13 | Test suite (A12) + GitHub Actions workflow | 1.5 | Must | B-11 | `pytest tests/ -v` passes with no key (provider mocked) |
| B-16 | PRD revision v2 + Stage 5 log | 1 | Must | B-11 | ≥ 1 substantive change with its trigger |
| B-17 | FastAPI endpoint `POST /tickets` (FR-13) | 1.5 | Should | B-10 | One ticket per channel returns a decision |
| B-12 | Prometheus metrics + Grafana dashboard | 2 | Should | B-10 | 5 panels from Setup Guide §06 |
| B-14 | Fairness audit, governance framework (risk register, incident procedure, kill switch), human review of 30 replies | 3.5 | Must | B-11 | Segment table filled from the run; review sample scored with rubric |
| B-15 | Report (20–30 pp), video (18–22 min, ≥ 7 min demo, recorded twice), packaging | 8 | Must | all | Project Instructions §11 checklist complete |
| | **Total** | **37.5** (+2.5 buffer = 40) | | | |

## 3. Weekly plan

| Week | What will be finished by the end of the week | Hours | Risk to this |
|---|---|---|---|
| Week 1 | B-02 ingest; B-03/04 retrieval; B-05 harness running end to end with stub routing; B-06 classifier | 8.5 (+1.5 buffer) | Chunking choice; non-fluent retrieval; calibration on ~100 held-out tickets |
| Week 2 | B-07/10 routing + log; B-08 generation; B-09 guardrails; B-10a escalation packet; B-10b failure handling | 10 | Free-tier rate limits (Gemma 429s on 30 Nov); JSON parse failures |
| Week 3 | **B-11 gate** (first session); B-13 tests + CI; B-16 PRD revision; B-17 API; B-12 monitoring; B-14 fairness + governance (start) | 10 | Run collapses mid-set: fix in the same week, before governance |
| Week 4 | B-14 human review sample; B-15 report, video (two takes), packaging; buffer | 10 | Video overruns: record the first take by mid-week |

## 4. Session detail for the build weeks

| Week / session | What will be finished | Hours |
|---|---|---|
| W1 S1 | B-02 ingest + tests | 1 |
| W1 S2 | B-03/04 retrieval, chunking comparison | 3 |
| W1 S3 | B-05 harness skeleton over 80 tickets | 2.5 |
| W1 S4 | B-06 classifier + calibration table | 2 |
| W2 S1 | B-07/10 routing + decision log | 2 |
| W2 S2 | B-08 generation | 2.5 |
| W2 S3 | B-09 guardrails | 2.5 |
| W2 S4 | B-10a packet, B-10b failure handling | 3 |
| W3 S1 | B-11 gate + fresh-clone rerun | 1.5 |
| W3 S2 | B-13 tests/CI, B-16 revision | 2.5 |
| W3 S3 | B-17 API, B-12 monitoring | 3.5 |
| W3 S4 | B-14 fairness + governance (part 1) | 2.5 |
| W4 S1 | B-14 human review (part 2) | 1 |
| W4 S2–S4 | B-15 report, video take 1 and 2, packaging | 8 |

## 5. What gets dropped

Already cut from v1.0:

| Item | Status | Consequence | What you will say about it in the report |
|---|---|---|---|
| Two-assessor review of 50 replies | Reduced to one assessor on 30 replies + PR-04 automated judge, with agreement rate between the two | Wider uncertainty on hallucination and CSAT proxy | State sample size and method as a limitation |
| FR-14 agent-assist mode for tier one | Deferred (Could) | Drafts appear only inside escalation packets | Natural next step |

If behind, cut in this order:

| Item | Cut order | Consequence of cutting it | What you will say about it in the report |
|---|---|---|---|
| B-12 Grafana dashboard (keep Prometheus counters) | 1st to go | No visual monitoring | Metrics instrumented; dashboard deferred |
| B-17 FastAPI endpoint (demo through the harness) | 2nd to go | Test step 6 run via CLI | API is a thin wrapper over a tested pipeline |
| Auto-answer limited to highest-precision intents; rest escalate | 3rd to go | Lower FCR; gate still passes | Scope cut to protect the end-to-end run (Build Spec §05) |

Never cut: the gate, guardrails, decision log, harness paths, PRD revision.

## 6. Daily check-in record

| Date | Finished since yesterday | Doing today | Blocked by |
|---|---|---|---|
| 30 Nov 2026 | Stages 1–3 drafts; environment set up and smoke-tested | Re-planned to 10 h/week × 4 weeks | — |
| 30 Nov 2026 (Week 1 done) | B-02 ingest, B-03/04 retrieval (3 chunkings compared), B-06 classifier, B-05 harness + validation run, 17 tests | Next: Week 2 — B-07/10 routing threshold + decision log, B-08 generation | Free Gemma models rate-limited; fallback `openrouter/free` |
| 1 Dec 2026 (Week 2 done) | B-07 routing threshold 0.65 chosen by cost from grouped CV; B-10 decision log; B-08 drafting via OpenRouter; B-09 five guardrails; B-10a hand-over packets + urgency queue; B-10b retries/fallback/cache/circuit breaker/kill switch; 34 tests | Next: Week 3 — the gate from a fresh clone, CI, PRD v2, API, monitoring | Resolved: Groq key added; validation on Groq: 58 of 80 answered automatically (72.5%), 0 private data, log reconciles. Open: 27.7-pt fluency gap (D-13) |
| 1 Dec 2026 (Week 3 done) | Answerability investigated (D-14); B-17 API; B-12 Prometheus + Grafana; B-13 GitHub Actions + cross-platform lock; B-11 gate from a fresh clone (80/80, reconciles); B-14 governance + fairness audit; B-16 PRD v2 + Stage 5 | Next: Week 4 — human review of 30 replies, report, video, packaging | Fresh clone exposed a uv install issue (fixed, D-15) |
| 3 Dec 2026 (Week 4 started) | Final run on merged code; 30-reply score sheet; report draft; video guide; folders | Next: Vivek scores replies, writes his sections, records the video | Needs Vivek's own work |
