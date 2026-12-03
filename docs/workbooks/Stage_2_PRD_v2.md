# Stage Two: Product Requirements Document (v2.0) — CloudServe Support Resolution System

*Forward Deployed AI Engineering · Capstone · Stage 2*

## 1. Document control

| Field | Value |
|---|---|
| Version | 2.0 (revised after the first full validation runs; changes listed in Stage 5 and marked **[v2]** below) |
| Written by | Vivek Ananth (drafted with AI assistance — declare in report) |
| Date | 30 November 2026 (v1.0); 1 December 2026 (v2.0) |
| Status | Revised |
| Approved by | Not approved: no real reviewer |

Evidence references use the Stage 1 workbook: **S1 §n** = section, **D1–D6** = disagreement rows.

## 2. The problem in one paragraph

> _Copied from Stage 1 §6 (DRAFT — keep the two in sync after you rewrite it)._
>
> CloudServe's support team is not short of answers; it is short of a way to reach them. Seven in ten tickets ask questions that CloudServe's own reviewed help articles already answer, yet agents cannot find those articles quickly in the words customers use, so they answer from memory, hesitate, and pass nearly four in ten of those answerable tickets up to senior staff, who then start again without any notes. Because the queue is worked oldest-first, the most urgent problems, and the largest customers, wait the longest. The result is half-day waits, fewer than half of tickets solved first time, and frustrated customers. What CloudServe needs is for every ticket to be matched to the right article straight away: answered directly, with the source shown, when that is safe, and otherwise passed to the right person with the summary, the relevant articles and what is still uncertain already attached.

## 3. Who this is for

| User group | What they need from this system | What they currently do instead | How you will know it worked for them |
|---|---|---|---|
| Customers raising tickets | A fast, honest answer with the source page, clearly labelled as automated; urgent problems seen first | Wait 8–12 h; search docs themselves and find the answer ~half the time (Ravi) | Auto-answered tickets reply in < 5 min; zero confidently-wrong replies in the reviewed sample; repeat contacts do not rise |
| Tier one support agents | Fewer repeat questions; for the rest, a ticket arriving with a draft and the relevant article attached | Keyword search they avoid; private answer files; escalate when unsure (Sofia) | Escalated-but-answerable share falls from 49% of escalations; agents don't have to clean up automated replies |
| Tier two and specialist agents | Escalations with a summary, predicted intent/urgency, sources consulted and what the system was unsure about | Read raw forwarded thread and re-ask the customer (Daniel) | 100% of escalations carry the context packet; fewer answerable tickets reach tier two |
| The head of support | FCR up, SLA met, every automated decision explainable for the compliance review; no extra agent workload | Reports a red number; canned-response library failed (Marcus) | FCR ≥ 60%, escalation ≤ 30–40%, complete decision log reconcilable to tickets |

## 4. Functional requirements

| ID | Requirement | Priority | Discovery evidence | Acceptance criteria |
|---|---|---|---|---|
| FR-01 | The system shall ingest tickets from email, chat, docs comments and forum and normalise them into one internal ticket object that preserves the original text, channel, tier, region and fluency, tolerating missing subject (chat) and unusual characters. | Must | S1 §2 channel row (4 channels; 155 chats have no subject) | One ticket per channel normalises without error; empty/missing fields do not raise (Build Spec A2) |
| FR-02 | The system shall classify every ticket into one of the 22 intents and one of 3 urgency levels, with a numeric confidence in [0,1] and the top-3 alternatives, and return a defined fallback (`unclear_request`, confidence 0) when it cannot classify. | Must | S1 §3 step 2; D5 (urgency unused) | Every output has intent, urgency, confidence ∈ [0,1], alternatives; precision ≥ 85% on held-out dev split (A3) |
| FR-03 | The classifier confidence shall be calibrated: within each confidence band, stated confidence is within 5 points of observed accuracy on held-out data. | Must | Brief governance condition; Marcus ("I'd rather it said nothing than something wrong") | Calibration table produced by the harness; max |stated − observed| ≤ 0.05 in bands with ≥ 20 items |
| FR-04 | The system shall retrieve passages from the 29-article corpus only, returning ranked passages with scores and `doc_id`s, and return no passages when the best score is below a relevance threshold. | Must | D4 (71% answerable; search is the failure); Ines (keyword search fails on customer phrasing) | Returned `doc_id`s exist in the corpus (A4); retrieval hit rate vs `expected_doc_ids` reported; empty result for irrelevant queries |
| FR-05 | **[v2]** The system shall auto-respond only when **all** hold: intent is not in the must-not set; intent confidence ≥ 0.80; calibrated P(auto) ≥ T, where T is the lowest-cost threshold on grouped cross-validated development data with a wrong automatic answer costing 3× an unnecessary escalation (proposed ratio, not yet approved by the client; T is currently 0.65); retrieval returned ≥ 1 passage above 0.30; the drafted answer is not marked unsure; all guardrails pass. Otherwise it escalates (or blocks, if a guardrail fired). Same input → same decision. | Must | D1, D6; Marcus failure condition; build evidence D-07 | Same ticket twice → identical decision (A5); zero auto-responses to `must_not_auto_respond` tickets; threshold sweep table published with every retrain |
| FR-06 | The system shall generate replies only from retrieved passages, cite the `doc_id` for each claim, state plainly when it is unsure, include a line saying the reply was drafted automatically, and never make commitments about refunds, timelines or data location. | Must | Ravi (honest, cited, labelled automated); Ines (wants the source article); Daniel (no money / data-location commitments) | Every citation resolves to a retrieved passage (A6); output parses into the defined schema |
| FR-07 | Every generated reply shall pass guardrails before release: private data, grounding (unsupported claims), instruction integrity (prompt injection), scope/commitments, confidence floor. Any failure blocks the reply and escalates; it is never redacted-and-sent. | Must | S1 §5 risk register; Marcus compliance | Engineered tickets for each guardrail are blocked (A7); guardrail results logged for every reply |
| FR-08 | Every escalation shall carry a context packet: one-paragraph summary, predicted intent/urgency with confidence, retrieved sources, a draft reply where one exists, and a plain statement of what the system was unsure about and why it escalated. | Must | Daniel ("show its working"); Sofia ("a draft and the relevant page") | 100% of escalations in a run include all packet fields |
| FR-09 | Every automated decision (classification, retrieval, routing, generation, validation) shall be written to a persistent decision log with the Governance Framework minimum fields, including prompt version and requirement IDs. | Must | Marcus (compliance review, "say why it did what it did") | Logged ticket count reconciles exactly with processed tickets (A8) |
| FR-10 | A single command shall run the full pipeline over any ticket file given by `--input`, writing results and a metrics report to `--output`, unattended, covering volume, business, technical, governance and fairness (tier, region, fluency) figures. | Must | Build Spec A9/A10; S1 D2/D3 (fairness segments) | Runs over validation set with no intervention; report contains every required figure |
| FR-11 | On provider timeout, rate limit, outage, empty retrieval or malformed input, the system shall degrade to escalation-with-context and continue the run, never crash. | Must | Free-tier rate limits; Marcus ("rather say nothing than something wrong") | Each failure condition induced in tests; run completes (A11) |
| FR-12 | **[v2]** Escalations shall be queued by predicted urgency then age, **and the packet shall state that predicted urgency is a hint** (text-only urgency accuracy ≈ 50%). | Should | D5; build evidence D-04 | Queue sorted; packet carries the urgency note |
| FR-13 | The system shall expose an API endpoint that accepts one ticket and returns the decision, reply or escalation packet. | Should | Build Spec test procedure step 6 | `POST /tickets` returns decision for one ticket per channel (built in week 3) |
| FR-14 | For escalated tickets that are answerable from docs, the system could offer the draft to tier one as an agent-assist suggestion rather than a customer reply. | Could | Sofia ("would save me half of every ticket"); D1 | Draft present in packet and flagged "for agent review" |
| FR-15 | The system will not answer feature requests, roadmap questions or unclear requests automatically. | Will not | Ines (nothing to retrieve); labels (must-not) | Covered by FR-05 zero must-not auto-responses |

## 5. Non-functional requirements

| ID | Category | Requirement | How it will be verified |
|---|---|---|---|
| NFR-01 | Latency | **[v2]** Automated first reply < 5 min from arrival (met). p95 < 3 s applies to classification + retrieval + routing (met: ~20 ms, 1 Dec); end-to-end p95 < 3 s is kept as the target: met at 20 s spacing (2.12 s), not met back to back on the free tier | Harness latency figures (median, p95) |
| NFR-02 | Availability | Pipeline continues when the model provider is down: tickets escalate with context; no crash | Test with provider disconnected (A11) |
| NFR-03 | Accuracy | Intent precision ≥ 85%; hallucination ≤ 5% on ≥ 50 human-reviewed replies; citation accuracy ≥ 95% | Harness + manual review sample |
| NFR-04 | Privacy | Zero private data in outbound replies; ticket fields of other customers never included in prompts; keys only in `.env` | PII scan of every reply; repo credential scan |
| NFR-05 | Auditability | 100% decision-log coverage; each decision reconstructable (input, prediction, confidence, sources, threshold, action, reason, prompt version) | Reconciliation in metrics report |
| NFR-06 | Fairness | **[v2]** < 5 points difference in routing accuracy across tier, region and fluency segments. **Release condition:** while the fluency gap exceeds 5 points on a sample of ≥ 100 tickets per group, automatic answers to non-fluent customers go to agent review instead of being sent | Fairness section of metrics report |
| NFR-07 | Cost | **[v2]** £0: Groq free tier first (1,000 requests/day), OpenRouter free tier as fallback (50/day without credits); ≤ 2 model calls per ticket; responses cached; local embeddings and vector store | Provider dashboard; no paid keys |
| NFR-08 | Reproducibility | Runs from a clean checkout by following README; deterministic routing | Fresh-clone rehearsal; A5 test |

## 6. What is deliberately out of scope

| Not building | Why not | What would have to change for this to be reconsidered |
|---|---|---|
| Customer-facing chat widget UI | The problem is findability and routing, not the delivery surface; API is enough to demonstrate | Client approves a channel rollout after evaluation |
| Answers to feature requests / roadmap / novel incidents | No source article; a wrong answer does most damage here (Ines) | Product team publishes a roadmap article |
| Any commitments on refunds, credits, timelines or data location | Contractual and compliance exposure (Daniel) | Legal-approved policy text added to the corpus |
| Ingesting agents' private snippet files | Unreviewed and partly stale (Daniel, Ines) | Ines reviews and publishes them as KB articles |
| Fine-tuning a model on historical replies | Would learn a failing operation (Dataset Guide) | Reviewed high-quality reply set available |
| Translation of non-English tickets | All tickets are English (some non-fluent) | Non-English tickets appear in volume |

## 7. Assumptions and their consequences

| ID | Assumption | Why you believe it | What happens if it is false | How you will find out |
|---|---|---|---|---|
| A-1 | Semantic retrieval with all-MiniLM-L6-v2 finds the expected article for most answerable tickets, including non-fluent ones | Articles are short and regular; tickets are templated | Auto-response rate stays low; fairness gap for non-fluent | Retrieval hit rate by fluency in dev evaluation |
| A-2 | A classifier on embeddings can reach ≥ 85% intent precision and be calibrated | 22 intents with distinctive vocabulary; 216 distinct bodies | Threshold meaningless; must escalate more | Held-out dev split, calibration table |
| A-3 | `must_not_auto_respond` labels capture the unsafe classes; billing and data-residency questions are safe if no commitments are made | Labels; brief | A billing dispute or residency claim is answered | Review of auto-responded billing/data tickets; Marcus decision (open question Q1) |
| A-4 | The free-tier LLM can follow a strict JSON schema with citations | Common capability of 8B instruct models | Parse failures → escalations | Parse-failure rate in harness |
| A-5 | The 29 articles are current | Ines reviews on rotation; `last_reviewed_days_ago` = 0 | Correct-looking answers that are stale | Cannot be tested from data — monitored by doc ID in logs |
| A-6 | Validation and hidden sets resemble the dev set | Dataset Guide says same population | Overfitted thresholds | Compare dev vs validation metrics |
| A-7 | Resolution time is a fair proxy for effort | Only timing field available | Effort analysis misleads prioritisation | Ask Marcus for agent time data (Q3) |

## 8. Success measures

| Measure | Baseline | Target | Measured how | Reported by |
|---|---|---|---|---|
| First contact resolution | 42% (43.8% in dev data) | ≥ 60% | Tickets auto-answered without escalation / total, in harness | Harness metrics report → Head of Support |
| Time to first reply | 8 to 12 hours | < 5 min for auto-answered; escalations ordered by urgency | Processing timestamp minus received (simulated) | Harness |
| Customer satisfaction | 3.2 / 5 (2.97 in dev data) | ≥ 4.0 proxy | Rubric scoring of ≥ 50 sampled replies by two reviewers | You (state method and limits) |
| Escalation rate | 58% (56.2% in dev data) | ≤ 30% (brief); realistic floor ≈ 38% because 37.8% of tickets are labelled `escalate` | Escalated / total | Harness |
| Repeat contacts | 21.6% (dev flag) | Halved | Not measurable offline; proxy = answers missing `must_mention` points | Report (limitation stated) |
| Must-not auto-responses | n/a | 0 | Count of auto-responses where label is must-not | Harness (governance) |

## 9. Open questions

| ID | Question | Why it matters | Owner | Resolve by |
|---|---|---|---|---|
| Q1 | Should billing and data-residency questions ever auto-respond, given Daniel's concern but labels allowing it? | Sets FR-05's must-not list | Marcus (role-played) / you | Before Stage 3 |
| Q2 | What is the enterprise SLA, and must enterprise tickets always be seen by a human? | Enterprise is currently served worst (D3) | Marcus | Before Stage 3 |
| Q3 | Is there agent hands-on time data? | Effort estimates rely on elapsed time | Marcus | Week 2 |
| Q4 | Which free model on OpenRouter/Groq is reliable enough for JSON output at this volume? (30 Nov 2026: pack default Llama 3.1 8B is now paid; candidates `google/gemma-4-31b-it:free`, `google/gemma-4-26b-a4b-it:free`) | A-4, rate limits, NFR-07 cost | You | Week 2 day 1 |
| Q5 | ~~Actual deadline~~ Resolved 30 Nov: 4 weeks at 10 h/week (40 h). See Stage 4 v1.2 | Drives Stage 4 schedule | You | Resolved |


## 10. Changes in v2.0 (summary; detail and triggers in Stage 5)

| Requirement | Change | Trigger |
|---|---|---|
| FR-05 | Threshold chosen by an explicit cost ratio; drafting + guardrails form a second gate | No threshold reaches 90% auto precision from text (D-07) |
| FR-12 | Urgency kept as a hint, labelled as such | Urgency ≈ 50% accurate; 67/78 repeated texts carry different urgency labels (D-04) |
| NFR-01 | Latency target split: pipeline vs model call | Free-tier model calls take ~8 s with rate-limit spacing |
| NFR-06 | Fairness gap turned into a release condition | 27.7-pt fluency gap on validation (D-13, D-14) |
| NFR-07 | Provider chain named (Groq, then OpenRouter) | OpenRouter 50/day cap stopped a run (D-10, D-11) |
| FR-13 | Built in week 3 (was cut in the 2-week plan) | 4-week plan |
