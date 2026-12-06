# Design decisions (with the evidence behind each)

Each entry: decision, evidence, trade-off, and the requirement it serves. Dates are build sessions.

## D-01 Classifier, not an LLM, for intent and urgency (FR-02, FR-03, A5) — Week 1
- **Decision:** MiniLM embeddings → logistic regression with isotonic calibration (`src/classify.py`).
- **Evidence:** held-out development split (grouped by ticket text, 375/125): intent macro precision **0.983**, accuracy 0.968; the 0.8–1.0 confidence band had stated 0.969 vs observed 0.983 (gap −1.4 pts). See `docs/classifier_report.md`.
- **Trade-off:** no free-text reasoning, but deterministic and calibrated, which LLM self-reported confidence is not.

## D-02 Index whole articles, not sections or character chunks (FR-04) — Week 1
- **Evidence** (`python -m scripts.compare_chunking`, 357 answerable dev tickets):

| Strategy | Chunks | hit@1 | hit@3 | hit@3 fluent | hit@3 non-fluent | Gap |
|---|---|---|---|---|---|---|
| section (by `##`) | 116 | 0.882 | 0.952 | 0.967 | 0.908 | 5.9 pts |
| chars 800/120 (Setup Guide default) | 58 | 0.899 | 0.950 | 0.959 | 0.920 | 3.9 pts |
| **whole article** | 29 | 0.874 | **0.958** | 0.963 | **0.943** | **2.0 pts** |

- **Decision:** whole article. Best hit@3, smallest fluency gap (the only option under the 5-point fairness condition with room to spare), and articles are short (~1,100 chars) so a whole article fits in the generation prompt without splitting Resolution steps.
- **Trade-off:** slightly lower hit@1 than character chunks; generation sees more text per source.

## D-03 Retrieval relevance threshold 0.30 (FR-04) — Week 1
- **Evidence:** off-topic queries score 0.04–0.21 (weather, gibberish, a poem, an injection attempt); the 10th percentile of the best score on answerable dev tickets is 0.455.
- **Finding:** unanswerable tickets score as high as answerable ones (median 0.54–0.60), because security and compliance tickets match security articles. **The score cannot decide answerability**; it only filters off-topic text. Answerability has to come from the classifier and routing.

## D-04 Urgency is reported but not used to auto-decide anything — Week 1 finding
- **Evidence:** 67 of 78 ticket texts that appear more than once in dev carry *different* urgency labels. The best possible accuracy from text alone is 73% (by memorising training text); held-out urgency accuracy is 49.6%, validation 41.2%, close to always guessing the majority class.
- **Consequence:** urgency depends on context not in the ticket (customer situation, time). FR-12 (order escalations by urgency) is weaker than PRD v1 assumed. Candidate PRD v2 change; see Stage 5.

## D-05 Validation figures are optimistic — Week 1 finding
- **Evidence:** 62 of 80 validation ticket texts appear word for word in the development set. Intent accuracy on validation is 100% for that reason.
- **Consequence:** report the grouped held-out dev figures as the honest estimate for the hidden 120-ticket set; state this caveat in the report.

## D-06 Stub routing is not yet safe enough — Week 1 finding, input to B-07
- **Evidence (validation, stub router, threshold 0.80):** 65 auto, 15 escalated; 0 must-not violations; but **18 auto-responded tickets should have escalated** (auto precision 72.3%). 17 of the 18 are labelled `answerable_from_docs = false`, spread over 12 intents (performance, data residency, rollback…). 35 of 215 distinct dev texts have mixed `expected_route` labels.
- **Consequence:** intent + confidence + retrieval is not enough to know the docs can answer *this* ticket. Week 2 adds the LLM's grounded "unsure" signal and the grounding guardrail, and picks the threshold from data.

## D-07 Routing threshold chosen from data by an explicit cost ratio; drafting is the second gate (FR-05) — Week 2
- **Decision:** a third classifier head predicts P(auto_respond) from the dev labels. Auto-answer only if: not a must-not topic, intent confidence ≥ 0.80, P(auto) ≥ **0.65**, and at least one relevant article. Then the model must find the answer in the articles (not `unsure`) and every guardrail must pass.
- **Evidence:** grouped 4-fold cross-validation sweep in `docs/classifier_report.md`. No threshold reaches 90% auto precision from ticket text alone; precision stays at 74–83% across thresholds, close to the 75.3% base rate of auto-respond labels among non-must-not tickets. Whether the articles answer a *particular* ticket is not visible in its wording.
- **Why 0.65:** lowest total cost when a wrong automatic answer costs 3× an unnecessary escalation (Marcus: "I would rather it said nothing than said something wrong"). The 3:1 ratio is a stated assumption, recorded for PRD v2 and open to the client; the sweep shows every alternative.
- **Trade-off:** at 0.65, 61.8% of dev tickets pass the first gate with 77% precision; the drafting gate and guardrails must catch the rest. The validation run measures how well they do.

## D-08 Grounding checked deterministically at runtime, not by a second LLM call (FR-07) — Week 2
- **Decision:** `src/guardrails.py` checks that (1) there is at least one citation, (2) every cited doc_id was retrieved, (3) each cited claim shares ≥ 50% of its content words with the cited article, and (4) every number in the answer appears in a cited article.
- **Why:** PR-03 (an LLM judge) doubles model calls on a rate-limited free tier, would fail whenever the provider fails, and is the same model judging itself. Deterministic checks are reproducible, work during an outage and give a reason that can be shown to an agent. PR-03 stays in the register for offline evaluation.
- **Trade-off:** word overlap can pass a paraphrase that changes meaning, and can fail a correct paraphrase. The week 4 human review measures both.

## D-09 Failure handling and the kill switch (FR-11, Governance §5) — Week 2
- Every model call has a 45 s timeout, 3 retries with backoff, then the fallback model (`openrouter/free`), then `ProviderUnavailable` → the ticket escalates with a template hand-over packet. After 3 consecutive total failures the client stops calling for 60 s, so an outage does not stall a 120-ticket run.
- Calls are spaced ≥ 3 s apart (free tier ~20 requests/minute) and cached on disk by prompt hash.
- **Kill switch:** `AUTO_RESPOND_ENABLED=false` in the environment makes every ticket escalate. Corrected 3 Dec: a running API must be restarted to see this variable. To stop a running API at once, create `storage/AUTO_RESPOND_OFF` (D-16).

## D-10 Free-tier daily cap: 50 free-model requests per day (NFR-07) — Week 2 finding
- **Evidence:** OpenRouter returned `429 Rate limit exceeded: free-models-per-day` (`X-RateLimit-Limit: 50`) during the Week 2 validation run on 1 Dec 2026. Accounts without purchased credits get 50 free-model requests per day; the Gemma free models were also rate-limited upstream on every call. Run `docs/runs/week2_validation_metrics.md`: 80/80 tickets processed, 0 errors, log reconciles, but 50 tickets escalated because the provider was unavailable, so only 10 were answered automatically.
- **What this means:** a full run needs roughly one model call per ticket that passes the first routing gate (~60% of tickets) plus one per escalation if the model writes the hand-over summary. 80 validation tickets ≈ 50–130 calls; the hidden 120-ticket set ≈ 75–190. Neither fits in 50/day.
- **Changes made:** model-written escalation summaries (PR-02) are now off by default (`ESCALATION_SUMMARY_LLM=false`); packets use the template summary, which needs no call. Drafting stays on. Cached replies make reruns free.
- **Still open (owner: student):** a provider whose free tier covers a 120-ticket run (Groq is the other provider the brief names), or accepting that the graded run degrades to escalation when the cap is hit, which the Build Spec says is not held against the submission. Paying for credits is excluded by the project rules.
- **This run also confirmed the degradation path (A11):** the circuit breaker kept the run moving (240 s for 80 tickets) instead of stalling on a dead provider.

## D-11 Groq first, OpenRouter as fallback (NFR-07, resolves D-10) — Week 2
- **Decision:** model chain `groq:openai/gpt-oss-120b → groq:qwen/qwen3.8-27b → openrouter:google/gemma-4-31b-it:free → openrouter:openrouter/free` (`LLM_MODELS` overrides). A provider without a key is skipped, so either key alone works.
- **Evidence:** Groq free tier allows 1,000 requests/day and 8,000 tokens/minute; our drafting prompt uses ~1,300 tokens and returned valid JSON in ~1 s on both Groq models. Calls to Groq are spaced 8 s apart to stay under the token limit, and `retry-after` is honoured on 429.
- **Result:** validation run of 80 tickets used 92 model calls (60 drafts + escalation summaries), 0 failures, 0 fallbacks, 734 s. Model-written escalation summaries are back on by default when a Groq key is present.

## D-12 Grounding must match numbers written as words — Week 2 fix
- **Evidence:** the first Groq run blocked 14 drafts; 11 were false positives because the articles write "thirty seconds" and "fifty, eighty and ninety-five per cent" while the model writes 30, 50, 80, 95.
- **Fix:** `numbers_in()` in `src/guardrails.py` reads number words as digits (guardrails v1.1, with tests). Rerun on the cached drafts: 2 blocked (1 claim with 43% word overlap, 1 commitment), 58 sent.

## D-13 The drafting gate does not yet recognise unanswerable tickets; non-fluent tickets are most affected — Week 2 finding
- **Evidence** (`docs/runs/week2_validation_metrics.md`): the model marked **0 of 60** drafts as unsure. 15 tickets were answered automatically that a senior agent would escalate (auto precision 74.1%); all are labelled not answerable from the documentation. **7 of the 15 are non-fluent tickets** (7 of 19 non-fluent vs 8 of 61 fluent), giving a 27.7-point routing-accuracy gap by fluency, far over the 5-point condition. Retrieval itself is not the cause (non-fluent hit@3 100%).
- **Reading:** the article covers the general topic, so the model writes a confident generic answer; non-fluent tickets give fewer of the specific details that would show the article does not fit. This is the "confident and wrong" risk Marcus named, and it falls unevenly.
- **Next (Week 3, before the gate run):** PR-01 v1.2 asks the model to check that the article addresses the customer's specific situation and to say unsure otherwise; measure the effect on these 15 tickets and on the fluency gap. If it does not close, auto-answering stays off for the affected intents or for low P(auto) non-fluent tickets, and the gap is reported.

## D-14 The answerability gap is not fixable from ticket text; the fluency gap is reported, not hidden — Week 3
- **Tried 1, rejected:** PR-01 v1.2 added an explicit "does the article fit this customer's situation" check with five criteria from the interviews. On 39 development tickets (19 labelled not answerable, 20 answerable) the model marked **0** unsure in either group, while writing fit checks such as "the article directly addresses raising a spend cap" for a ticket asking CloudServe to raise it. Reverted to v1.1 to save tokens (`scripts/eval_answerability.py` reproduces the test).
- **Tried 2, rejected:** rule-based signals (already tried the fix, no change on our side, only some users, asks for an account action, stopped/ongoing, urgent). On 413 non-must-not dev tickets each signal fires on escalate-labelled and auto-labelled tickets at about the base rate (e.g. "already tried": 26/102 vs 65/311), so it does not discriminate.
- **Why:** identical ticket texts carry different `expected_route` labels (35 of 215 texts in dev). Whether the articles suffice depends on context outside the ticket (account state, incident status).
- **Fluency gap:** validation shows 7 of 19 non-fluent vs 8 of 61 fluent tickets answered automatically when they should escalate (Fisher exact p = 0.039, small sample). In dev the opposite holds: non-fluent non-must-not tickets are *less* often labelled escalate (19.2% vs 26.4%). The gap is real in this sample, uncertain in size, and is reported in `docs/governance.md` with a mitigation (sampled human review of automatic answers to non-fluent customers) rather than tuned away on the validation set.

## D-15 Clean-checkout gate (A1, A9, A10) — Week 3
- Cloned the repo into an empty folder, installed with uv and an extra flag because the README's uv command failed (so the README was not followed literally; corrected 3 Dec, see D-16), ran 40 tests, trained, ran the 80 validation tickets unattended: 80/80 decisions, 0 errors, log reconciles, report produced (`docs/runs/week3_gate_fresh_clone_metrics.md`). Model replies were served from the cache of the 1 Dec run to stay inside Groq's daily token allowance; the retrained classifier produced identical prompts, so every call hit the cache.
- **Found and fixed by the rehearsal:** `uv pip install -r requirements.txt` failed in the clean clone (uv uses only the first index that has a package, and the PyTorch CPU index has an old `certifi`). README now leads with `pip`, which merges indexes, and gives the uv flag.

## D-16 Open items after the 2 December check
- **Clean install (2 Dec):** pip install from the README worked in a clean clone; 40 tests passed; 80 tickets ran with 81 model calls and 0 failures. This replaces the saved-answer run in D-15 as the clean-checkout evidence.
- **Same ticket, same decision (A5):** answers are saved by prompt, so a repeat uses the same draft. Rerunning all 80 tickets changed 0 decisions. If the saved answers are deleted, the model may word a draft differently, so a decision could change; the `seed` setting reduces this but does not guarantee it. An outage can also change a decision.
- **Hand-over to a person:** the API puts escalated and blocked tickets in `person_queue` (`GET /queue`, `POST /queue/{id}/done`). It does not notify anyone. `REVIEW_MODE=all` makes a person approve every draft. Off by default.
- **Kill switch:** `storage/AUTO_RESPOND_OFF` is checked before drafting and again before sending.
- **Bug fixed:** the decision log failed when called from a second thread.
- **Speed:** p95 automatic reply 2.12 s over 60 replies, nothing saved, tickets 20 s apart (slowest 4.97 s). Run back to back, the free token limit makes p95 about 55 s (30 development drafts). The earlier fixed 8 s gap was replaced with a token budget.
- **Drafting check (B-08, 30 development tickets):** gpt-oss-120b gave 30/30 valid replies, 92/92 citations to found articles, 28/30 passed grounding. gpt-oss-20b: 30/30, 88/88, 28/30, and faster. Kept 120b.
- **Fairness is not met.** On 500 development tickets (routing only, grouped cross-validation, T=0.65) the gaps are fluency 0.6, tier 2.2, channel 1.9 and region 11.5 points. On validation after drafting: fluency 22.4, region 17.3, tier 16.1, length 13.8, channel 10.3. The 5-point limit is set by the pack and was not changed; thresholds were not tuned on validation. No single threshold tried (0.5 to 0.8) brought every development gap under 5 points.
- **Wrong answers:** 16 of 60 automatic answers were labelled for a person (73.3% correct routing). Unchanged.
- **Monitoring:** started on Rancher Desktop. Prometheus could not reach the API because of `extra_hosts`; that line was removed. Ports are limited to this computer.
- **Runs on the validation set:** it was run more than once, which the pack allows. Besides the runs in `docs/runs`, two folders were deleted on 1 Dec: one unfinished, and one complete run where 59 tickets escalated because the model returned invalid output. The number check (D-12) was changed after looking at validation results.

## D-17 Money-back requests and follow-up promises (guardrails v1.2, routing v1.1)
- **Problem (3 Dec):** the refund test ticket got an automatic reply saying "A specialist will follow up". Sent replies join no waiting list, so nobody would have followed up.
- **Fix 1:** a ticket asking for money back goes to a person before any draft is written.
- **Fix 2:** a draft that says a person will act next is blocked, so the ticket joins the waiting list.
- **Checked:** neither rule fired on the 500 development tickets, the 80 validation tickets or the 120 saved drafts from two runs. So there were no false alarms, but that data has no real refund requests either. The evidence that the rules catch them is the hand-written tests and the demo ticket.
- **Limit:** both rules look for set wording, so an unusual wording can be missed.

## D-18 Final check of merged code (3 December)
- Clean clone of `develop` (a0de48c): pip install worked, 86 tests passed, model trained.
- 80 validation tickets, nothing saved, 20 s apart: 57 answered, 20 escalated, 3 blocked, 0 errors, 75 model calls, reply p95 1.96 s. Report: `docs/runs/final_validation_metrics.md`.
- A rerun with saved answers changed 0 decisions. With no model keys, all 80 tickets escalated and the run finished.
- The follow-up rule blocked VAL-0013, VAL-0040 and VAL-0041. All three said "we'll investigate further" if the customer still had questions, which is a conditional offer. The labels say all three could be answered, so the rule cost three good answers. It was not changed after this result.
- Fairness is still not met: tier 20.8, region 20.7, fluency 17.5, channel 12.8, length 6.9 points. 16 of 57 answers were labelled for a person.
- The fluency gap fell from 22.4 partly because the new rule blocked correct replies to fluent customers. That is not a fairness improvement.

## D-19 LangGraph runs the ticket steps
- **Before:** the steps were plain Python in one function. LangGraph was installed but unused, although Project Brief section 09 names it.
- **Now:** `src/pipeline.py` is a LangGraph graph. The only way to `reply` is through `draft`, `check_reply` and `send_check`. A step that fails goes to `safety`, then to a person.
- **Checked:** with the same saved answers, old and new code gave the same result and the same log rows on all 580 tickets. On development tickets most answers were not saved, so this compared the outage path there. All 99 tests pass.
- **Cost:** 24.3 ms per ticket against 22.5 ms, without model calls (500 tickets).
- **Privacy:** LangSmith tracing is switched off in code, so ticket text is not sent there.
- **LangChain:** LangGraph uses langchain-core underneath. The code does not use LangChain directly: the model, search and prompt code already works and has its own retries, saved answers and checks.

## D-20 Course documents read again, including the pictures
- The first reading extracted text only, so the Project Brief pictures were missed.
- **Added to match them:** LangChain for prompts, model calls and search; hybrid search; a feedback loop (`/corrections`); `docs/architecture.md`; an evaluation prompt file. Governance section 4 also asks for names and addresses to be blocked, so that was added.
- **Correction to D-02:** its figures left out the 0.30 cut-off. With it, meaning-only search gives hit@3 94.4% (fluent 95.9, non-fluent 89.7). Hybrid gives 94.7% (96.3, 89.7) and hit@1 89.6% against 87.4%. The language gap is 6.2 and 6.6 points, so hybrid did not improve fairness. Equal weights were used and not tuned.
- **Removed:** AI-written problem statements, as the instructions say AI must not write them.
- **Still different:** the picture shows a few-shot classifier chain. This project uses a trained classifier (D-01). Waiting for Vivek to decide.
- **Names limit:** a name is caught only if this process has seen it as a full customer name, or it follows a greeting.
- **Not rerun:** the 80 validation tickets, because the Project Brief says run once and the Dataset Guide says use as often as you like.

## D-21 Classifier kept; one run of the 80 validation tickets on the final code (6 December)
- **Classifier:** Vivek decided to keep the trained classifier (D-01) rather than the few-shot chain in the Project Brief picture. Topic accuracy 96%; the high-confidence band is calibrated. The lower confidence bands are not within 5 points (classifier report), which is still open.
- **Run:** clean clone of `develop` at 17fb472, 107 tests passed, model trained, all 80 validation tickets, nothing saved, 20 s apart, 74 model calls, 0 errors. Report: `docs/runs/final_validation_metrics.md`.
- **Results:** 60 answered, 20 to a person, 0 blocked. Reply time p95 1.29 s. Fairness gaps: language 22.4, region 17.3, plan 16.1, length 13.8, channel 10.3 points.
- **Wrong automatic answers:** 16 of 60 are labelled for a person. All 16 were checked by reading the ticket and the reply: 15 are labelled not answerable from the articles and 1 (VAL-0038) answerable but for a person. In each case the reply follows a real article. None was a must-not topic. Whether each reply would have helped needs the human review.
- The three replies blocked by the follow-up rule on 3 December were worded differently this time and were not blocked.
