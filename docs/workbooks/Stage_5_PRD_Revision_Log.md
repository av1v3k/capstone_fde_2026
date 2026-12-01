# Stage Five: Requirements Revision Log

*Forward Deployed AI Engineering · Capstone · Stage 5*

> **Status: not yet completed — cannot be filled honestly before the build.** This log records what the build and the first full validation run show was wrong in PRD v1.0. Filling it in now would mean inventing findings. Below is the scaffold plus the v1 assumptions to test, so the revision is a considered update when the run happens (sprint item B-16, end of week two).

## 1. Revision summary

| Field | Value |
|---|---|
| New version number | 2.0 |
| Date of revision | _[after first full validation run]_ |
| Who carried out the revision | _[you]_ |
| Who reviewed and agreed it | _[ ]_ |
| Number of requirements changed | _[ ]_ |
| Number of requirements added | _[ ]_ |
| Number of requirements removed | _[ ]_ |

## 2. The changes

| Requirement ID | What it said in version one | What it says now | What prompted the change | Agreed by |
|---|---|---|---|---|
| _[ ]_ | | | _[specific run result, e.g. metric + value]_ | |

## 3. Assumptions to check after the first run

Copied from PRD v1.0 §7. Fill "Did it hold?" from evidence only.

| Assumption from version one | Did it hold? | What you found instead | What you changed because of it |
|---|---|---|---|
| A-1 MiniLM retrieval finds the expected article for most answerable tickets, incl. non-fluent | **Held (Week 1 evidence)** | hit@3 95.8% on 357 answerable dev tickets; non-fluent 94.3% vs fluent 96.3% with whole-article indexing. Section chunking would have opened a 5.9-pt gap. | Chunking set to whole article (decisions D-02) |
| A-2 Embedding classifier reaches ≥ 85% precision and is calibrated | **Held for intent; failed for urgency** (Week 1 evidence) | Intent macro precision 0.983 on grouped held-out dev. Urgency 49.6%: 67 of 78 repeated texts carry different urgency labels, so text cannot predict it. | _Candidate change to FR-12 at revision_ |
| A-3 Must-not labels capture unsafe classes; billing/residency safe without commitments | | _review auto-answered billing/data tickets_ | |
| A-4 Free-tier LLM follows strict JSON with citations | **Held only with JSON mode** (Week 2) | Without `response_format` the free router sent reasoning models that returned prose; 59 of 80 tickets escalated. With JSON mode, 10/10 drafts parsed and 100% of citations resolved. | JSON mode + `require_parameters` in `src/llm.py` |
| A-5 The 29 articles are current | | _not testable offline; note_ | |
| A-6 Validation resembles dev | **Too closely** (Week 1 evidence) | 62 of 80 validation texts appear verbatim in dev; validation intent accuracy 100% is optimistic. | Report grouped held-out dev figures as the honest estimate |
| A-7 Resolution time is a fair effort proxy | | | |

### Candidate changes observed in Week 1 (confirm at the revision after the gate)

| Requirement | Evidence | Likely change |
|---|---|---|
| FR-05 routing | Stub router auto-answered 18 validation tickets that should escalate (auto precision 72.3%); 17 of 18 labelled not answerable from docs. Retrieval score cannot separate answerable from unanswerable (D-03). | Add an answerability signal (grounded draft "unsure" + grounding guardrail) as a routing condition |
| FR-12 urgency ordering | Urgency not predictable from text (D-04) | Downgrade from ordering by predicted urgency to "order by age, flag predicted-high for review", or drop |
| NFR-07 cost (free tier) | OpenRouter allows 50 free-model requests/day without credits; a run needs more (D-10): 50 of 80 tickets escalated on the cap. Switched to Groq first (1,000/day): 80 tickets, 92 calls, 0 failures (D-11). | Name Groq as primary provider with OpenRouter fallback; state run time (~12 min / 80 tickets) |
| FR-05 / NFR-06 answerability and fairness | Model marked 0 of 60 drafts unsure; 15 tickets auto-answered that should escalate, 7 of them non-fluent; 27.7-pt fluency gap (D-13) | Strengthen the answerability check (PR-01 v1.2); add the fluency gap as a release condition for auto-answering |
| FR-05 routing (cost ratio) | No routing threshold reaches 90% auto precision from text alone (D-07) | Record the 3:1 wrong-answer cost ratio as a client-approved parameter |
| FR-03 calibration check | 0.8–1.0 band well calibrated; lower bands have too few tickets (n = 2 and 6) to verify | Require calibration only for bands with ≥ 20 tickets; report n |

## 4. What you decided not to change

| What looked wrong | Why you left it | What it would have cost to change | Revisit when? |
|---|---|---|---|
| | | | |

## 5. Reflection — write in your own words (assessed as your judgement)

| Question | Your answer |
|---|---|
| What did you most misunderstand about the problem when you wrote version one? | |
| Which piece of discovery work would have caught it earlier? | |
| What would you do differently if you started this project again on Monday? | |
| What is still uncertain, and what would you need to resolve it? | |
