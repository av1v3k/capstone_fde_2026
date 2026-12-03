# Stage Five: Requirements Revision Log

*Forward Deployed AI Engineering · Capstone · Stage 5*

> **Status: Sections 1–4 completed from build evidence (1 Dec 2026). Section 5, the reflection, is yours to write: the pack assesses it as your own judgement.** Revised PRD: `Stage_2_PRD_v2.md`.

## 1. Revision summary

| Field | Value |
|---|---|
| New version number | 2.0 |
| Date of revision | 1 December 2026 |
| Who carried out the revision | Vivek Ananth (drafted with AI assistance — declare) |
| Who reviewed and agreed it | Not yet reviewed |
| Number of requirements changed | 5 (FR-05, FR-12, NFR-01, NFR-06, NFR-07) |
| Number of requirements added | 0 (FR-13 moved from cut to built) |
| Number of requirements removed | 0 |

## 2. The changes

| Requirement ID | What it said in version one | What it says now | What prompted the change | Agreed by |
|---|---|---|---|---|
| FR-05 | Auto-respond if not must-not, intent confidence ≥ threshold T chosen from data, ≥ 1 passage, guardrails pass | Adds calibrated P(auto) ≥ 0.65 chosen by a 3:1 wrong-answer cost, plus "draft not unsure" as a second gate | Stub router auto-answered 18 validation tickets that should escalate (auto precision 72.3%); threshold sweep showed no T reaches 90% precision from text (D-06, D-07) | Not yet agreed |
| FR-12 | Order escalations by predicted urgency then age | Same, but packet states urgency is a hint | Urgency accuracy 49.6% (held-out dev), 41.2% (validation); 67 of 78 repeated texts carry different urgency labels (D-04) | |
| NFR-01 | p95 < 3 s end to end | 3 s target split on 1 Dec, then restored for the full reply on 3 Dec: 2.12 s at 20 s spacing | Free-tier model calls ~8 s median with 8 s spacing for Groq's 8k tokens/min (week 2 run) | |
| NFR-06 | < 5 pts or reported with explanation | Release condition: non-fluent automatic answers go to agent review while the gap > 5 pts | Fluency routing-accuracy gap 27.7 pts (7/19 vs 8/61 wrongly auto-answered, p = 0.039) (D-13, D-14) | |
| NFR-07 | £0, free-tier provider | Names Groq primary + OpenRouter fallback; ≤ 2 calls per ticket | OpenRouter's 50 requests/day cap escalated 50 of 80 tickets in one run (D-10) | |

## 3. Assumptions to check after the first run

Copied from PRD v1.0 §7. Fill "Did it hold?" from evidence only.

| Assumption from version one | Did it hold? | What you found instead | What you changed because of it |
|---|---|---|---|
| A-1 MiniLM retrieval finds the expected article for most answerable tickets, incl. non-fluent | **Held (Week 1 evidence)** | hit@3 95.8% on 357 answerable dev tickets; non-fluent 94.3% vs fluent 96.3% with whole-article indexing. Section chunking would have opened a 5.9-pt gap. | Chunking set to whole article (decisions D-02) |
| A-2 Embedding classifier reaches ≥ 85% precision and is calibrated | **Held for intent; failed for urgency** (Week 1 evidence) | Intent macro precision 0.983 on grouped held-out dev. Urgency 49.6%: 67 of 78 repeated texts carry different urgency labels, so text cannot predict it. | _Candidate change to FR-12 at revision_ |
| A-3 Must-not labels capture unsafe classes; billing/residency safe without commitments | **Partly** | 0 must-not violations, but data_residency tickets were among those wrongly auto-answered (2 of 15); commitment guardrail blocked 1 data/billing commitment | Kept as an open question for Marcus (Q1); evidence attached |
| A-4 Free-tier LLM follows strict JSON with citations | **Held only with JSON mode** (Week 2) | Without `response_format` the free router sent reasoning models that returned prose; 59 of 80 tickets escalated. With JSON mode, 10/10 drafts parsed and 100% of citations resolved. | JSON mode + `require_parameters` in `src/llm.py` |
| A-5 The 29 articles are current | **Not testable** | All `last_reviewed_days_ago` = 0 | Citations logged per answer so staleness can be traced (R-05) |
| A-6 Validation resembles dev | **Too closely** (Week 1 evidence) | 62 of 80 validation texts appear verbatim in dev; validation intent accuracy 100% is optimistic. | Report grouped held-out dev figures as the honest estimate |
| A-7 Resolution time is a fair effort proxy | **Untested** | No agent-time data available | Effort shares stated as indicative in Stage 1 |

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
| Validation intent accuracy is 100% (inflated by 62/80 duplicated texts) | It is a property of the data, not the system; reported with the caveat and grouped CV figures used instead | Nothing to change in the system | When the hidden-set result is available |
| The model never says unsure (0 of 60 drafts, 0 of 39 dev tests with a stricter prompt) | A stricter prompt and rule-based signals both failed on dev data; labels are not predictable from text (D-14) | Another model or a trained answerability classifier: more data needed than the 500 dev tickets, and more free-tier quota | After shadow-mode data from real agents exists |
| Escalation rate target ≤ 30% vs labels saying 37.8% should escalate | Meeting the target exactly would mean answering tickets that should go to a person | Lower threshold → more wrong answers (sweep table) | With Marcus, as part of approving the cost ratio |
| Retrieval threshold 0.30 cannot separate answerable from unanswerable | It only filters off-topic text; answerability is handled by routing | — | — |

### Evidence list for the reflection (facts only; the answers are for Vivek to write)

- Urgency could not be predicted: 67 of 78 repeated texts have mixed labels (D-04).
- The model never said it was unsure in 60 drafts (D-13); a stricter prompt did not help (D-14).
- OpenRouter's limit of 50 free requests a day stopped a run (D-10).
- The first clean-checkout run used saved answers (D-15, D-16).
- The number check blocked correct replies because articles spell numbers as words (D-12).
- Still open: fairness above 5 points, 16 of 60 answers labelled for a person (D-16).

## 5. Reflection — write in your own words (assessed as your judgement)

| Question | Your answer |
|---|---|
| What did you most misunderstand about the problem when you wrote version one? | |
| Which piece of discovery work would have caught it earlier? | |
| What would you do differently if you started this project again on Monday? | |
| What is still uncertain, and what would you need to resolve it? | |
