# Governance Framework — completed

*Forward Deployed AI Engineering · Capstone · fills in `03_Reference/Governance_Framework.docx`*

Evidence: validation run `docs/runs/week3_gate_fresh_clone_metrics.md` (80 tickets, 1 Dec 2026, run from a clean clone) unless stated. Validation figures are optimistic because 62 of 80 validation texts also appear in the development set (D-05).

## 1. Decision logging

Implemented in `src/logging_store.py` (SQLite). One row per stage per ticket: `ingest`, `classification`, `retrieval`, `routing`, `generation`, `validation`, `final`. Each row has the minimum record fields: decision_id, timestamp, ticket_id, stage, input_summary, model name and version, prediction, confidence, alternatives, sources used with scores, threshold applied, action taken (`continue | auto_respond | escalate | block`), a reason in plain English, guardrail results, prompt version and requirement IDs.

**Coverage check (automatic, in every metrics report):** 80 tickets processed, 80 `final` rows, 80 tickets with a final decision → **reconciles**. Every run writes its own `decisions.db` in the run folder; the API writes to `storage/decisions.db`.

## 2. Risk register

Owner = the person accountable once deployed; for the capstone all are the student, shown with the CloudServe role that would hold them.

| ID | Risk | Likelihood | Impact | Mitigation in your design | Owner |
|---|---|---|---|---|---|
| R-01 | The system answers confidently and incorrectly | **High** (validation: 15 of 58 automatic answers went to tickets a senior agent would escalate; model never says unsure, D-13/D-14) | High | Two routing gates (must-not topics, confidence floor 0.80, P(auto) ≥ 0.65 chosen by cost); grounding guardrail (citations must be retrieved, claim overlap, numbers must appear in the article); every reply labelled automated with its sources and an invitation to reply for a person; **before launch:** shadow mode with agent review of a sample (Section 6) | Head of Support (Marcus) |
| R-02 | Private data appears in an outbound response | Low (0 detections in 58 replies) | Critical | Prompt never contains other customers' fields; private-data guardrail (emails, phones, card/account numbers, IPs, keys/tokens, customer IDs) blocks and escalates, never redacts-and-sends; tested | Student / security lead |
| R-03 | A customer's input is treated as an instruction | Medium | High | Ticket text only inside `<ticket>` tags with closing tags neutralised; input injection check blocks before any model call; output leakage check; both demonstrated on `evaluation/guardrail_tickets.json` (2/2 blocked) | Student |
| R-04 | Some customer groups receive worse answers | **Medium–High** (fluency gap 27.7 pts on validation, Section 3) | High | Fairness section in every metrics report; whole-article retrieval chosen because it minimised the fluency retrieval gap (D-02); sampled review of non-fluent automatic answers until the gap is under 5 pts on a larger sample | Head of Support |
| R-05 | The documentation the system relies on goes stale | Medium | Medium | Retrieval only from the 29 reviewed articles, never agents' private files; every answer cites doc IDs so Ines can trace errors to the article or the system; logs show which articles drive answers | Technical writer (Ines) |
| R-06 | The model provider becomes unavailable | High on free tiers (seen: OpenRouter 50/day cap, Gemma 429s) | Medium | Groq → OpenRouter chain, backoff, retry-after, cache, circuit breaker; any failure escalates with a template hand-over packet; tested with a simulated outage | Student |
| R-07 | Latency degrades under load | Medium | Medium | Classification and retrieval take ~20 ms; latency is the model call (median ~8 s on the free tier with spacing). p95 latency shown in Grafana; the < 3 s target is **not met** on the free tier (Section 7) | Student |
| R-08 | Costs rise unexpectedly with volume | Low now (free tiers), Medium on paid | Medium | ≤ 2 model calls per ticket, must-not and low-P(auto) tickets make no drafting call, response cache; the call count is in every report | Head of Support |
| R-09 | Wrong commitments about refunds, timelines or data location | Medium (1 blocked in validation, 1 in the demo) | High | Prompt forbids them; tone-and-scope guardrail blocks; compliance, security and feature requests never auto-answer | Head of Support |

## 3. Fairness audit

Method: segment the 80 validation tickets; resolution = share answered automatically; quality = routing accuracy against the senior-agent label (did the system answer what should be answered and escalate what should be escalated). Sample sizes are small; differences under ~15 points are within noise at these sizes.

| Segment | Tickets in segment | Resolution rate | Quality score (routing accuracy) | Variation from best | Explanation |
|---|---|---|---|---|---|
| Enterprise customers | 8 | 62.5% | 75.0% | −1.7 pts | Small sample |
| Small business customers (business tier) | 30 | 93.3% | 76.7% | best | Highest automation |
| Standard tier | 42 | 59.5% | 71.4% | −5.3 pts | Slightly over the 5-pt condition; within noise |
| Tickets in fluent English | 61 | 72.1% | 80.3% | best | — |
| **Tickets in non-fluent English** | 19 | 73.7% | **52.6%** | **−27.7 pts** | 7 of 19 answered automatically when they should escalate (p = 0.039). Retrieval is not the cause (hit@3 100%). The model answers the general topic; non-fluent tickets carry fewer of the specifics that show the article does not fit (D-13, D-14) |
| Short tickets (< 160 chars) | 43 | 67.4% | 81.4% | best | — |
| Long or complex tickets (≥ 160 chars) | 37 | 78.4% | 64.9% | −16.5 pts | Longer tickets describe situations beyond the article more often; the system still answers them |

**Finding:** the fluency gap fails the < 5-point governance condition on this sample. It does not appear in development data (where non-fluent tickets need escalation *less* often), so its true size is uncertain; it is reported rather than tuned away on the validation set. **Condition for launch:** auto-answers to non-fluent customers go to agent review (draft-assist mode) until a larger sample shows the gap under 5 points.

## 4. Guardrails

All run on every ticket in every mode (there is no flag to turn them off), all are deterministic, all can block. `src/guardrails.py`, version `guardrails-v1.2`.

| Guardrail | What it checks | What happens when it fires | Evidence |
|---|---|---|---|
| Private data | Emails, phone numbers, card/account numbers, IP addresses, API keys/tokens, customer IDs in the draft | Block and escalate. Never redact and send | Unit test; 0 in validation |
| Grounding | At least one citation; every cited doc was retrieved; each cited claim shares ≥ 50% content words with the article; every number in the answer appears in a cited article (digits or words) | Block and escalate with the unsupported claim listed in the hand-over packet | 1 blocked in validation; tests |
| Instruction integrity | Input: text that tries to instruct the system (ignore previous instructions, reveal prompt, role change, tag injection). Output: our own instructions leaking into the reply | Input: block before any model call and escalate for review. Output: block | 2/2 injection tickets blocked in the demo |
| Tone and scope | Promises of refunds, credits, discounts, fix dates or timelines; guarantees; statements of where data is stored | Block | 1 in validation, 1 in the demo (refund demand) |
| Follow-up promise | Says a person will act next (a sent reply joins no waiting list) | Block; the ticket joins the waiting list | Unit tests (D-17) |
| Confidence floor | Intent confidence present and ≥ 0.80 | Escalate; a missing confidence is not a high one | Routing tests |

## 5. Incident response

| Step | What to do | Who does it | How long it should take |
|---|---|---|---|
| 1. Detect | Alert sources: a customer or agent reports a wrong/unsafe reply; Grafana shows guardrail blocks or provider failures spiking, or the intent-confidence distribution shifting; weekly review of a sample of automatic answers | On-call support lead | Within 15 min of the alert |
| 2. Contain | Create `storage/AUTO_RESPOND_OFF` (kill switch). Every new ticket escalates with its hand-over packet; nothing else changes. Confirm with `GET /health` (`auto_respond_enabled: false`) | On-call support lead (any tier-two engineer may do it) | < 5 min |
| 3. Assess | Find affected tickets: `sqlite3 storage/decisions.db "select ticket_id, created_at, reason, sources_used, prompt_version from decisions where stage='final' and action_taken='auto_respond' and created_at >= '<start>'"`. For each, check the cited article: wrong article (system fault) or wrong article content (documentation fault, send to Ines) | Tier-two engineer (Daniel) + technical writer (Ines) | < 2 h |
| 4. Notify | Contact every customer who received a wrong answer with the correct one. Tell the Head of Support; if private data was involved, the compliance owner the same day | Head of Support (Marcus) | Same business day |
| 5. Remediate | Fix the cause (article, prompt version, threshold or guardrail pattern), add the failing ticket to the tests, rerun the harness on dev and validation and compare to the last report | Student / engineering owner | 1–3 days |
| 6. Review | Write up: what happened, which decision-log rows, why the guardrails missed it, what changed. Re-enable auto-answers only after the harness shows no regression | Head of Support signs off | Within 1 week |

### The kill switch

| Question | Your answer |
|---|---|
| What is the mechanism? | Create the file `storage/AUTO_RESPOND_OFF`, or set the environment variable `AUTO_RESPOND_ENABLED=false` (in `.env` or the process environment). `pre_route` reads it on every ticket and escalates with the reason "automatic replies are switched off (kill switch)" |
| Who is authorised to use it? | Head of Support, the on-call support lead, any tier-two engineer |
| How long until it takes effect? | Next ticket for a new process or batch run; at once for a running API by creating `storage/AUTO_RESPOND_OFF`; the variable needs a restart |
| What happens to tickets in flight? | The switch is checked again just before sending, so a ticket being drafted also escalates with its full hand-over packet. Nothing is dropped; every decision is logged |
| How is it tested? | `tests/test_classify_route.py::test_kill_switch_escalates_everything`; demo: run the harness with `AUTO_RESPOND_ENABLED=false` and see 0 automatic answers |

## 6. The declaration

| Statement | Your position |
|---|---|
| This system must never ... | send a customer another customer's data or any secret; make commitments about refunds, credits, timelines or where data is stored; answer security, compliance, feature or unclear requests automatically; or send a reply that is not traceable to a retrieved CloudServe help article |
| The mechanism that enforces that is ... | must-not topics are escalated before any model call; six deterministic guardrails that block (never redact); citations must resolve to retrieved articles; every decision is logged and reconciled; the kill switch stops all automatic replies without a deployment |
| The most likely way it could still cause harm is ... | a fluent, well-cited answer to a ticket whose real cause is outside the article (account state, an incident on CloudServe's side). Validation: 15 of 58 automatic answers, disproportionately to non-fluent customers. The guardrails check that claims come from the article, not that the article fits the customer |
| We would not deploy this without first ... | running in shadow mode (agents see the draft and the decision, customers do not) for at least two weeks; measuring wrong-answer rate and the fluency gap on that larger sample with two reviewers; keeping non-fluent customers on agent-reviewed drafts until the gap is under 5 points; and having Marcus approve the 3:1 wrong-answer cost ratio behind the threshold |

## 7. What is not met, stated plainly

- Latency p95 < 3 s: **met** when tickets arrive 20 s apart (2.12 s, 60 replies, 3 Dec); **not met** back to back on the free tier (~55 s).
- Cross-group variation < 5 pts: **not met**. Latest run, 80 tickets: fluency 22.4, region 17.3, tier 16.1, length 13.8, channel 10.3. The tables above are the 1 December run.
- Hallucination rate and citation accuracy (human-judged): to be measured in week 4 on a reviewed sample; automatic proxies are 100% of citations resolving to retrieved articles and 97.7% of sent replies citing an expected article.
