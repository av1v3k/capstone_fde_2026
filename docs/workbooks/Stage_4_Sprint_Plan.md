# Stage Four: Sprint Plan (v1.1)

*Forward Deployed AI Engineering · Capstone · Stage 4*

| Field | Value |
|---|---|
| Capacity | **10 hours per week** |
| Time to deadline | **2 weeks** (Week A = build to the gate; Week B = harden, govern, present) |
| Total budget | **20 hours** |
| Already done before Week A | Stages 1–3 drafts, environment and dependency setup, smoke test (model call + embeddings) |

> The full backlog in v1.0 was ~75 hours. With 20 hours, the plan protects what the pack treats as non-negotiable: the gate (A9), the 12 acceptance criteria, the decision log, guardrails, the compulsory PRD revision, and the video and report. Everything else is cut or reduced, as recorded in Section 5.

## 1. Your capacity

| Week | Hours realistically available | Other commitments that week | Days you cannot work |
|---|---|---|---|
| Week A (build) | 10 | _[ ]_ | _[ ]_ |
| Week B (harden + present) | 10 | _[ ]_ | _[ ]_ |

Rule: anything blocking for more than 30 minutes gets written in Section 6 and worked around the same session. At 10 h/week there is no slack for a lost afternoon.

## 2. The backlog (re-estimated to fit 20 h)

| ID | Item | Est. hours | Priority | Depends on | Definition of done |
|---|---|---|---|---|---|
| B-01 | Environment and dependency setup | 0 (done) | Must | — | Python 3.11 venv, re-pinned stack, `scripts/smoke_test.py` returns a model reply |
| B-02 | Data loading and normalisation (FR-01) | 1 | Must | B-01 | One ticket per channel normalises; missing subject and odd characters handled |
| B-03/04 | Chunk by article section, embed, Chroma retrieval with relevance threshold (FR-04) | 2 | Must | B-02 | Known question returns the right doc_id; threshold set from dev; one chunking comparison recorded |
| B-05 | Evaluation harness with `--input/--output` and metrics report (FR-10) | 2 | Must | B-02 | Runs over 80 validation tickets; writes metrics.json + metrics.md with all required groups incl. fairness segments |
| B-06 | Intent/urgency classifier with calibrated confidence (FR-02/03) | 1.5 | Must | B-02 | Held-out dev precision and calibration table produced |
| B-07/10 | Routing, threshold from data, decision log in SQLite (FR-05, FR-09) | 1.5 | Must | B-06 | Determinism test; zero must-not auto-routes; log reconciles with tickets |
| B-08 | Grounded generation with citations (FR-06) | 1.5 | Must | B-04 | PR-01 parses; citations ⊆ retrieved |
| B-09 | Guardrails: PII, grounding (deterministic citation check + regex; PR-03 optional), injection, commitments (FR-07) | 1.5 | Must | B-08 | Engineered ticket per guardrail is blocked |
| B-10a | Escalation packet + urgency ordering (FR-08, FR-12) | 0.5 | Must | B-07 | Template packet (PR-02 only if time); escalations sorted by urgency |
| B-10b | Failure handling: timeout, 429 backoff, fallback model, cache, outage → escalate (FR-11) | 1 | Must | B-08 | Induced failures don't stop the run |
| B-11 | **THE GATE**: full unattended validation run, then repeat from a fresh clone | 1 | Must | B-05, B-09 | One command, no intervention, metrics report produced |
| B-13 | Tests (A12) + CI workflow file | 1 | Must | B-11 | `pytest tests/ -v` passes with no key (provider mocked) |
| B-14 | Fairness audit + governance framework (risk register, incident steps, kill switch = env flag) | 1.5 | Must | B-11 | Filled from the run's segment figures |
| B-16 | PRD revision v2 + Stage 5 log | 0.5 | Must | B-11 | ≥ 1 substantive change with trigger |
| B-15 | Report (20–30 pp) + video (18–22 min, 7 min demo) + packaging | 4.5 | Must | all | Checklist in Project Instructions §11 complete |
| | **Total** | **20** | | | |

## 3. Week A plan (10 h): build to the gate

| Session | What will be finished by the end of the session | Hours | Risk to this |
|---|---|---|---|
| A1 | B-02 ingest; B-03/04 retrieval | 3 | Chunking choice; non-fluent retrieval quality |
| A2 | B-05 harness skeleton running over 80 tickets with stub routing | 2 | — |
| A3 | B-06 classifier; B-07/10 routing + decision log | 3 | Calibration with ~100 held-out dev tickets |
| A4 | B-08 generation (start) | 2 | Free-tier rate limits (Gemma 429s on 30 Nov); JSON parse failures |

## 4. Week B plan (10 h): gate, governance, presentation

| Session | What will be finished by the end of the session | Hours | Risk to this |
|---|---|---|---|
| B1 | B-09 guardrails; B-10a packet; B-10b failure handling | 3 | Rate limits during testing; use cache |
| B2 | **B-11 gate** (validation run + fresh-clone rerun); B-13 tests + CI; B-16 revision | 2.5 | Run collapses mid-set; fix and rerun |
| B3 | B-14 fairness + governance | 1.5 | — |
| B4 | B-15 report, video (record twice if possible), package | 3 | Video overruns; this is the most under-budgeted item |

## 5. What gets dropped

Already cut to fit 20 hours:

| Item | Status | Consequence | What you will say about it in the report |
|---|---|---|---|
| Grafana dashboard (Setup Guide §06) | Cut; Prometheus counters only if time | No visual monitoring | Metrics designed and instrumented; dashboard deferred |
| FastAPI endpoint (FR-13) | Cut; demo through the harness on single-ticket files | Test step 6 run via CLI | API is a thin wrapper over a tested pipeline |
| Two-assessor review of 50 replies for hallucination rate | Reduced to one assessor on 20 replies + PR-04 automated judge | Wider uncertainty on hallucination and CSAT proxy | State sample size and single assessor as a limitation |
| LLM escalation summary (PR-02) and LLM grounding judge (PR-03) | Optional; deterministic versions first | Less fluent summaries | Deterministic checks are stronger controls anyway |

If still behind, cut in this order:

| Item | Cut order | Consequence of cutting it | What you will say about it in the report |
|---|---|---|---|
| CI workflow file (keep local `pytest`) | 1st to go | No automated CI | A12 still met by the documented test command |
| Auto-answer limited to the highest-precision intents; everything else escalates | 2nd to go | Lower FCR; gate still passes | Scope cut to protect the end-to-end run (Build Spec §05) |
| Second video take | 3rd to go | Rougher video | — |

Never cut: the gate, guardrails, decision log, harness paths, PRD revision.

## 6. Daily check-in record

| Date | Finished since yesterday | Doing today | Blocked by |
|---|---|---|---|
| 30 Nov 2026 | Stages 1–3 drafts; environment set up and smoke-tested | Re-planned to 10 h/week × 2 weeks | — |
