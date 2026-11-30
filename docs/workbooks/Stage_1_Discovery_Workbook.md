# Stage One: Discovery Workbook — CloudServe Solutions

*Forward Deployed AI Engineering · Capstone · Stage 1*

| Field | Value |
|---|---|
| Completed by | _[your name]_ |
| Date | 30 November 2026 |
| Evidence used | `Stakeholder_Interviews.docx` (5 transcripts); `development_tickets.json` (500 tickets); `documentation.json` (29 articles); `ground_truth_responses.json` (200 answers) |
| Validation set | Not opened for analysis (only its size and schema were checked) |

> **Authorship note.** The figures below were computed from the development set with a script (kept in the repo as `scripts/discovery_stats.py`). The interview summaries quote the transcripts. Section 6 (the problem statement) is marked **DRAFT**: the pack requires the problem statement to be your own judgement, so rewrite it in your own words before submission and declare AI assistance in the report.

> **Caveat on "effort".** The data has no agent hands-on time. `history.resolution_time_minutes` is elapsed time to resolution, used here as the best available proxy for effort. Treat effort shares as indicative.

---

## 1. What the interviews tell you

| Who | What they told you | What they appear not to know | What you want to verify in the data |
|---|---|---|---|
| **Marcus Adeyemi**, Head of Support | 500+ tickets/week, six agents, 8–12 h first response against a 2 h SLA. FCR is 42% vs a 65% benchmark and is the number he really cares about; an escalated ticket costs ~4× a resolved one. Failure = sending a wrong answer, or creating more agent work (as canned responses did). Enterprise customers must not get worse service. Compliance review in autumn, so decisions must be explainable. | What tickets are actually about ("I would be guessing"). What is *inside* the escalations (Daniel). That repeat contacts exist at all. | Intent mix; FCR and escalation rate; whether escalations are genuinely hard; enterprise vs other tiers; whether CSAT really is 3.2. |
| **Sofia Restrepo**, Tier 1 Agent | 40–70 tickets each morning, sorted **by age**. ~7 in 10 are repeat questions she could answer without looking anything up (4–5 min); unusual ones take ~40 min and are often escalated anyway. Documentation is good but **search is painful**, so agents keep private answer files. Escalates when she doesn't know, isn't confident, or it's security. Wants a draft plus the relevant page, not auto-send. Says non-fluent tickets take longer and have the worst CSAT. | That sorting by age ignores urgency. Whether non-fluent tickets really do have the worst CSAT. | Share answerable from docs; time on answerable vs unanswerable tickets; non-fluent outcomes; urgency vs time to resolve. |
| **Daniel Okonkwo**, Tier 2 Engineer | About **half of what reaches him** could have been solved by tier one with confidence or the right page. Escalations arrive as a raw forward, no summary, so he re-asks the customer. Wants context: summary, relevant docs, what the agent was unsure about. Warns that private snippet files contain stale answers. Never automate security/compromise, billing disputes, or data location. | How large the "answerable but escalated" share really is in numbers. | Share of escalated tickets that were answerable from docs or labelled `auto_respond`. Which intents are labelled `must_not_auto_respond`. |
| **Ines Varga**, Technical Writer | 29 KB articles covering auth, deployment, API, billing, data, security, account. Reviewed on rotation and accurate. Support team does not use them; answers are reconstructed from memory. Cause is **keyword search on titles** vs customer phrasing ("my deployment keeps dying" vs "container health check failures"). Wants citations so she can tell article errors from system errors. Not covered: feature requests, roadmap, novel incidents. | That Sofia's complaint was about findability, not content quality. How many tickets the articles would actually answer. | Proportion answerable from docs; which intents have no article; whether the docs-comment channel performs differently. |
| **Ravi Menon**, Customer (business plan) | Slow but decent. Waiting cost depends on urgency: a failing deployment at 9 am is serious, a pagination question is not, but it's the same queue. Finds the answer himself in docs about half the time. Accepts automated first replies if honest, cited, and labelled as automated. Believes an enterprise colleague gets answers in about an hour; a widening tier gap would hurt renewal. | Whether enterprise actually gets faster service. | Resolution time by urgency; resolution time by tier. |

### Where the accounts disagree

| The disagreement | Who says what | How the data settles it | What follows from the answer |
|---|---|---|---|
| **D1. Are escalations genuinely hard?** | Marcus treats the escalation rate as tickets tier one *cannot* resolve. Daniel says about half could have been resolved at tier one. | Of 281 historically escalated tickets, **138 (49.1%) were answerable from the documentation** and **92 (32.7%) are labelled `expected_route = auto_respond`**. Daniel is right. | A large part of the escalation rate is a findability/confidence problem, not a capability gap. Escalations should carry a summary, sources and the stated uncertainty. |
| **D2. Do non-fluent customers get the worst outcomes?** | Sofia: non-fluent tickets take longer and have "our worst satisfaction scores". | Partly. Non-fluent tickets (120, 24%) **are slower**: mean resolution 466 min vs 408 (p75 974 vs 770). But their CSAT is **not** worse: 3.04 vs 2.95, and FCR is 45.8% vs 43.2%. The worst CSAT segments are actually intent-based (compliance 2.35, unclear 2.40, performance 2.48). | Keep non-fluent as a fairness segment because it is slower and because retrieval on non-standard phrasing is a known risk. Do not claim a CSAT gap that the data doesn't show. Re-test on the system's outputs. |
| **D3. Does enterprise get better service?** | Marcus implies enterprise has a better agreement; Ravi's colleague on enterprise "gets answers in about an hour". | No. Enterprise has the **lowest FCR (37.3%)** and the **slowest median resolution (369 min)** vs business 141 min and standard 266 min. Enterprise medium-urgency tickets resolve first contact only 23.7% of the time. | The tier gap Ravi fears already runs the other way in this sample. Fairness by tier must be measured, and the design must not assume enterprise is already well served. |
| **D4. Is the documentation the problem?** | Ines thought Sofia meant the docs were bad. Sofia says the docs are fine and search is the problem. | **357 of 500 (71.4%)** tickets are answerable from existing docs. When an answerable ticket is resolved first time, median resolution is **32 min, CSAT 3.41**. When an answerable ticket is escalated, median is **716 min, CSAT 2.56**. | The answers exist. The failure is getting the right article to the agent (or customer) for the way the customer phrased it. Semantic retrieval with citations is the core capability. |
| **D5. What does "slow" mean?** | Marcus reports average response time because it's in the SLA. Ravi says cost of waiting depends on urgency. | High-urgency tickets are handled **slower**, not faster: median resolution **342 min (high) vs 188 (medium) vs 132 (low)**; FCR 39.7% vs 48.4%. Only 40% of high-urgency tickets resolve within 2 h. Sofia's sort-by-age queue explains this. | Urgency must be predicted and used for prioritisation and escalation ordering, not just logged. |
| **D6. Which topics are too risky to automate?** | Daniel: security, billing disputes and data location. Dataset labels mark `must_not_auto_respond` only for security_incident, compliance_request, feature_request and unclear_request (87 tickets). | Partly settled. `billing_query` and `data_residency` are **not** labelled must-not, and most are labelled auto-respondable. But `data_residency` has a 31% historical FCR. | Treat the labels as the minimum; add a conservative rule for billing *disputes* and data-residency *commitments* (guardrail: no commitments about money or data location). Logged as an open question for Marcus. |

### What nobody said

| What was never mentioned | Why you would have expected it | How you will check it |
|---|---|---|
| **Repeat contacts** (21.6% of tickets are flagged `repeat_contact`). Marcus said repeats are "not measured". | Repeat contacts are the hidden cost of closing without solving. | Data: 21.6% overall, **35.0%** for unanswerable tickets, **50%** for feature requests, 42% for compliance. Measured in the harness. |
| **The docs-comment channel is the worst performer**: FCR 34.6%, median resolution 466 min, 33% repeat. | These are comments *on the documentation itself*: the place answers should be easiest. Nobody, including Ines, raised it. | Channel breakdown (Section 2). Ines is the owner to ask. |
| **Urgency is not used** anywhere in the current process. | A platform company with deploy-blocking tickets. | D5. |
| **Measured CSAT is lower than reported**: 2.97 in the data vs 3.2 reported. | Marcus's headline number. | Mean of `history.csat_rating` over 500 tickets. Could be sample vs full-population difference; flag, don't over-claim. |
| **The queue is extremely repetitive**: only 216 distinct ticket bodies among 500; the single most common question appears 14 times. | Supports Sofia's "seven out of ten", but nobody quantified it. | Body de-duplication count. |
| **The forum**: nobody described how support handles forum threads where customers answer first. | It is one of four channels in the brief. | Forum median resolution is only 54 min (FCR 50.9%), the best of the channels, consistent with community answers arriving first. |

---

## 2. What the ticket data shows

Source: `development_tickets.json`, 500 tickets, received 1 March – 30 May 2026, 220 distinct customers.

| What to measure | Your figure | Where the figure came from | What surprised you about it |
|---|---|---|---|
| Total tickets in the sample | 500 | `len(dev)` | Covers 13 weeks, so ~38/week: this is a sample, not the full 500/week volume. |
| Split by channel | Email 212 (42.4%), chat 155 (31.0%), docs comment 78 (15.6%), forum 55 (11.0%) | count of `channel` | Docs comments have the worst FCR (34.6%) and slowest median (466 min). Chat has the lowest CSAT (2.72) despite being the "fast" channel. |
| Split by intent category | 22 intents, fairly flat: largest data_export & data_residency 5.8% each, rollback 5.6%, deployment_failure 5.4%; smallest rate_limit 2.6% | count of `labels.intent` | No dominant intent. A rule for "the top 3 questions" would not cover much; breadth matters. |
| Split by urgency | Medium 226 (45.2%), high 146 (29.2%), low 128 (25.6%) | `labels.urgency` | High urgency is resolved **slowest** (median 342 min) and has the lowest FCR (39.7%). |
| Proportion resolved on first contact | 43.8% (escalation 56.2%) | `history.first_contact_resolution`, `history.escalated` | Matches Marcus's 42% / 58% closely. |
| Average satisfaction rating | 2.97 / 5 (distribution 1:89, 2:107, 3:114, 4:109, 5:81) | mean `history.csat_rating` | Lower than the 3.2 reported. 39% of ratings are 1 or 2. |
| Most frequent single question | "How do I revert to an earlier revision? The release we put out this morning is causing errors…" (rollback_request) — 14 occurrences | exact-match count on `body` | Only 216 distinct bodies in 500 tickets. |
| Proportion answerable from existing documentation | **71.4% (357/500)**. Of these, 138 (38.7%) were still escalated. | `labels.answerable_from_docs` | Answerable + escalated tickets consume **46.2%** of total resolution time, almost as much as all unanswerable tickets (50.6%). |
| Proportion marked non-fluent, and their outcomes | 24.0% (120). FCR 45.8%, CSAT 3.04, mean resolution 466 min (fluent: 43.2%, 2.95, 408 min) | `language_fluency` | Slower but not less satisfied. Contradicts Sofia on CSAT (D2). |
| Outcomes by customer tier | Enterprise (83): FCR 37.3%, median 369 min, CSAT 3.05. Business (164): 48.2%, 141 min, 2.91. Standard (253): 43.1%, 266 min, 2.98. | grouped `customer_tier` | Enterprise is served worst on FCR and speed (D3). |
| Proportion that are repeat contacts | 21.6% (`history.repeat_contact`) | `history.repeat_contact` | Unanswerable tickets 35%; feature requests 50%. A naive same-customer/same-intent/7-day recount finds only 1, so the flag is the only usable source. |

Additional cuts used later:

| Cut | Figure |
|---|---|
| Must-not-auto-respond tickets | 87 (17.4%): security_incident 26, compliance_request 26, feature_request 20, unclear_request 15 |
| Expected route in labels | auto_respond 311 (62.2%), escalate 189 (37.8%) |
| Region | Asia-Pacific has the lowest docs-answerable share (63.9%) and FCR 39.5%; Latin America lowest CSAT (2.73) |
| Within 2 h (resolution, not first reply) | 45% overall; 40% high urgency |
| Ticket length | Median body 141 characters; all channels similar. Chat tickets have no subject (155 empty). No empty bodies. |
| Private data in ticket text | No emails, keys, IPs or long digit strings found by pattern scan. Customer name and ID are separate fields. |
| Injection-style text | None found by pattern scan. The guardrail must still be built and tested with engineered tickets. |

---

## 3. Where the time actually goes

Effort proxy = share of total `resolution_time_minutes`.

| Ticket category | Share of volume | Estimated share of effort | Why the two differ | Evidence for your estimate |
|---|---|---|---|---|
| Answerable from docs, resolved first contact | 43.8% (219) | ~3% | Median 32 min; quick when the agent knows the answer. | Sofia: 4–5 min when seen before. |
| **Answerable from docs, but escalated** | **27.6% (138)** | **46.2%** | Median 716 min. Second handling, re-asking the customer, no context passed. | Daniel's "half of what reaches me"; D1, D4. |
| Not answerable from docs | 28.6% (143) | 50.6% | Median 750 min; genuinely needs a human. | Ines: feature requests, roadmap, novel incidents. |
| of which must-not-auto-respond (security, compliance, feature, unclear) | 17.4% (87) | 28.6% | Always escalated by policy. | Labels; Daniel; Sofia ("security every time"). |
| Security incident | 5.2% | 9.7% | Highest single-intent effort. | Intent table. |
| Compliance request | 5.2% | 8.4% | Always escalated; worst CSAT (2.35). | Intent table. |
| Feature request | 4.0% | 6.9% | No answer exists; 50% repeat contact. | Intent table. |
| SSO configuration | 5.2% | 2.4% | Well documented; 73% FCR. | Intent table. |
| Rate limit | 2.6% | 0.8% | Easiest category; 77% FCR. | Intent table. |

### The steps an agent takes on a typical ticket

Reconstructed from Sofia's and Daniel's interviews.

| Step | What the agent does | Roughly how long | Could this be automated? Say why or why not |
|---|---|---|---|
| 1 | Open the queue and sort by age; pick the oldest | Seconds per ticket, but it sets the order for everything | **Yes, partly.** Ordering by predicted urgency (and SLA risk) instead of age is a classification task; D5 shows age order delays urgent work. |
| 2 | Read and interpret the ticket (longer for non-fluent writing) | 1–5 min; more for non-fluent | **Partly.** Intent/urgency classification and a one-line restatement help, but the human still owns ambiguous cases (unclear_request always escalates). |
| 3 | Find the answer: recall, private snippet file, or painful keyword search | The largest variable cost: minutes when remembered, up to ~40 min when not | **Yes.** Semantic retrieval over the 29 reviewed articles replaces keyword search and private files (Ines, Sofia). This is where the evidence says the time is lost. |
| 4 | Write the reply | A few minutes | **Yes, with guardrails.** A grounded, cited draft. Auto-send only above a measured confidence threshold. |
| 5 | Decide whether to escalate; forward raw ticket to tier two | Seconds for tier one; then tier two re-reads the whole thread | **Yes.** Escalate with a summary, sources and the stated uncertainty attached (Daniel). The decision itself stays a threshold the client can audit. |

---

## 4. What the client counts as success

| Measure | Who watches it | Current value | What they would call success | How confident are you in this? |
|---|---|---|---|---|
| Time to first reply | Marcus → executive team (SLA) | 8–12 h reported. Data has resolution time only: median 214 min, mean 422 min | Under 2 h (SLA); brief targets under 5 min for automated first reply | Medium. The data lacks a first-reply timestamp, so this baseline is Marcus's figure. |
| First contact resolution | Marcus (what he actually cares about) | 42% reported; 43.8% in data | 60% (brief), 65% (benchmark Marcus quotes) | High. Data and interview agree. |
| Escalation rate | Marcus; felt by Daniel | 58% reported; 56.2% in data | ≤ 30% | High. |
| Customer satisfaction | Marcus; account managers at renewal | 3.2 reported; 2.97 in data | 4.0+ | Medium. Data is lower than the reported figure. |
| Repeat contacts | Nobody | 21.6% in data; "not measured" | Halved | Medium. Flag exists in data but nobody owns the measure. |
| Wrong answers sent | Marcus, Ravi, Sofia (fear) | Not measured | Zero confidently-wrong answers on public channels | High that it matters; no baseline. |

### The sentence test

| Prompt | Your answer |
|---|---|
| This project will have been worth doing if, within three months of launch, … | … first contact resolution rises from about 44% to at least 60%, mainly by resolving the 28% of tickets that are answerable from existing documentation but are currently escalated, without any increase in repeat contacts (21.6%) or in complaints about wrong answers. |
| We will know it did not work if we see … | … the escalation rate stay above ~50%, repeat contacts rise above 21.6%, any private data or confidently wrong answer reaching a customer, or a quality gap of more than 5 points between customer tiers or fluency groups. |
| The measure the client will actually be judged on internally is … | … the SLA first-response time Marcus reports upward, but the measure that drives his cost base, and the one he says he cares about, is first contact resolution. |

---

## 5. Data, constraints and risk

| Data source | What it contains | Quality and gaps | Access constraints | Private data present? |
|---|---|---|---|---|
| Support tickets | 500 dev + 80 validation tickets: channel, text, tier, region, fluency, labels, history | Highly templated (216 distinct bodies). No first-reply timestamp, only resolution time. No agent hands-on time. Chat has no subject. | Dev: use freely. Validation: check against, do not tune. Hidden 120-ticket set: never seen. | Yes: customer name and ID fields. No PII found inside bodies by pattern scan. |
| Documentation | 29 reviewed KB articles in 10 categories, regular markdown structure (~1–1.3k chars each) | Accurate per Ines. `last_reviewed_days_ago` is 0 for all, so staleness cannot be tested from data. No article for feature requests or unclear requests (by design). | Use freely; this is the only retrieval corpus. | No. |
| Past resolutions | 200 senior-agent reference answers with must_mention / must_not_claim | Good for evaluation. Not the agents' private snippet files (which Daniel and Ines say are unreviewed and partly stale; we don't have them and should not use them). | Use for reference and comparison, not as the test set. | No customer data observed in the sample read. |
| Customer records | Tier, region, fluency per ticket | No contract/SLA terms per tier; no account history beyond the ticket. | Use only for routing context and fairness segmentation. Never echo another customer's details. | Yes (name, ID). |

### Initial risk register

| What could go wrong | How likely | How bad | Who it affects | First thought on preventing it |
|---|---|---|---|---|
| The system answers confidently and incorrectly | Medium | High (Marcus: screenshot on the internet within the hour) | Customers, Sofia (picks up follow-ups), CloudServe reputation | Answer only when classification confidence is calibrated and above a measured threshold **and** retrieval returns a relevant article; grounding guardrail blocks unsupported claims; label replies as automated with the cited page (Ravi). |
| Private information appears in a reply | Low | Critical (zero tolerance) | Customers, compliance review | PII guardrail on every outbound response; block and escalate, never redact-and-send; never include other customers' fields in the prompt. |
| Some customers get consistently worse answers | Medium | High (renewals, Ravi) | Non-fluent writers, enterprise, Asia-Pacific/LatAm | Fairness audit by tier, region, fluency on every evaluation run; check retrieval hit rate for non-fluent phrasing. |
| The documentation the system relies on goes out of date | Medium | Medium | Customers; Ines | Cite doc IDs on every answer so Ines can trace errors; log doc IDs used; never retrieve from private snippet files. |
| A must-not topic (security, compliance, money, data location commitments) is auto-answered | Medium | Critical | Customers, compliance | Hard rule on `must_not` intents regardless of confidence; tone/scope guardrail blocks commitments about refunds, timelines or data location. |
| Customer text redirects the system (prompt injection) | Low | High | All | Delimit ticket text as data; instruction-integrity guardrail; engineered test tickets. |
| The model provider is unavailable or rate-limits | High (free tier) | Medium | All customers | Back-off, caching, and fall back to escalation with context rather than failing (A11). |

---

## 6. The problem statement — **DRAFT for you to rewrite**

| Element | Your statement | Which section and row supports it |
|---|---|---|
| What the client asked for | A chatbot that answers the easy tickets so agents can focus on hard ones. | §1 Marcus |
| What the evidence suggests they actually need | A way to get the right, already-written, reviewed answer to the agent or customer quickly, with the source attached, and to send everything else to the right person with context. | §1 D1, D4; §2 answerable row; §3 step 3 |
| The gap between those two | The answers already exist: 71% of tickets are answerable from the 29 reviewed articles. The failure is findability and confidence, not a lack of answers or of agent skill. A chatbot alone doesn't fix escalations arriving without context, urgent tickets queued by age, or the risk of confident wrong answers. | §2 answerable; §1 D1, D5; §3 |
| Who is affected and how | Customers wait hours for answers that exist (Ravi finds them himself half the time). Tier one loses time searching and is afraid of being wrong. Tier two spends nearly half its load on answerable tickets with no context. Urgent and enterprise tickets do worst. | §1 all; §2 tier/urgency; §3 |
| What will change if this is solved | Answerable tickets get a cited reply in minutes; FCR moves toward 60%; escalations arrive with summary, sources and stated uncertainty; urgent tickets are seen first; Marcus can explain every automated decision at his compliance review. | §4 sentence test |
| What is explicitly not in scope | Answering feature requests, roadmap or novel incidents; any commitment about refunds, timelines or data location; replacing agents; consolidating agents' private snippet files. | §1 Ines, Daniel; §2 must-not row |

### The one paragraph version — **DRAFT**

> CloudServe's support team is not short of answers; it is short of a way to reach them. Seven in ten tickets ask questions that CloudServe's own reviewed help articles already answer, yet agents cannot find those articles quickly in the words customers use, so they answer from memory, hesitate, and pass nearly four in ten of those answerable tickets up to senior staff, who then start again without any notes. Because the queue is worked oldest-first, the most urgent problems, and the largest customers, wait the longest. The result is half-day waits, fewer than half of tickets solved first time, and frustrated customers. What CloudServe needs is for every ticket to be matched to the right article straight away: answered directly, with the source shown, when that is safe, and otherwise passed to the right person with the summary, the relevant articles and what is still uncertain already attached.

**Check against each interviewee (before moving to Stage 2):** Marcus would recognise it but may be surprised by the enterprise finding. Sofia would agree with "findability" but may object that her CSAT claim about non-fluent customers is not reflected (the data does not support it). Daniel would agree. Ines would agree, and it vindicates the articles. Ravi would recognise the urgency point. _[Take it back to them — in this exercise, re-read each transcript — and record any objection here.]_
