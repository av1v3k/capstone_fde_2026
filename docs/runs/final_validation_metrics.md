# Evaluation run 20261203T083621Z

- Input: `/Users/vivekananth/Documents/FDE_course/FDE_Capstone_Complete/Capstone_Pack/05_Datasets/validation_tickets.json` (80 tickets)
- Started 2026-12-03T08:36:21+00:00, took 1588.6 s
- Pipeline: clf-v1.1, route-v1.1, guardrails-v1.2, retrieval=whole@0.3, intent floor=0.8, P(auto) threshold=0.65, pace=20.0s, models=groq:openai/gpt-oss-120b → groq:qwen/qwen3.8-27b, openrouter:google/gemma-4-31b-it:free, openrouter:openrouter/free
- Model calls: {'calls': 75, 'cache_hits': 8, 'retries': 0, 'fallback_used': 0, 'failures': 0}

## Volume

| Processed | Auto-respond | Escalated | Blocked | Errors |
|---|---|---|---|---|
| 80 | 57 | 20 | 3 | 0 |

## Business (simulated)

- First contact resolution (auto share): **71.2%** (baseline 42%, target ≥ 60%)
- Escalation rate: **28.7%** (baseline 58%, target ≤ 30%)
- Processing time per ticket: median 1.182 s, mean 1.242 s
- Time to first reply for automatic answers: median 1.2 s, p95 2.0 s (baseline 8–12 h, target < 5 min)
- Automatic reply time p95: 1.96 s in full; 1.96 s leaving out waits for the free-tier limit (that second figure is not the < 3 s target)
- Simulated offline: FCR = share answered automatically with a grounded, guardrail-checked reply. Whether the customer's problem was actually solved needs the human review sample (week 4).

## Technical

- Intent macro precision: 1.0 (target ≥ 0.85); accuracy 100.0%
- Urgency accuracy: 41.2%
- Retrieval hit@1 / hit@3 on answerable tickets: 92.5% / 96.2%
- Routing accuracy vs expected route: 71.2%
- Latency: median 1.182 s, p95 1.956 s (target p95 < 3 s; includes free-tier model calls and rate-limit spacing)
- Drafts: 60, model unsure: 0, citations resolving to retrieved articles: 100.0% (target ≥ 95%), sent replies citing an expected article: 97.6%
- Models used for drafts: {'groq:openai/gpt-oss-120b': 60}

## Governance

- Decisions recorded: 80 of 80 tickets
- Must-not-auto-respond violations: **0** (must be 0)
- Auto-responded but should have escalated: 16 (auto precision 71.9%)
- Guardrail activations: {'follow_up_promise': 3}
- Private data detected and blocked: 0; in sent replies: **0** (must be 0)
- Escalations with a complete hand-over packet: 100.0%
- Decision log: {'rows_by_stage': {'classification': 80, 'final': 80, 'generation': 60, 'ingest': 80, 'retrieval': 80, 'routing': 80, 'validation': 60}, 'final_actions': {'auto_respond': 57, 'block': 3, 'escalate': 20}, 'tickets_with_final_decision': 80, 'reconciles': True}

### Why tickets were escalated

| Reason | Tickets |
|---|---|
| tickets like this usually need a person | 18 |
| no help article was relevant enough to answer from | 8 |
| 'unclear request' is a topic that always goes to a person | 6 |
| 'security incident' is a topic that always goes to a person | 4 |
| reply blocked by guardrail(s) | 3 |
| 'feature request' is a topic that always goes to a person | 3 |
| 'compliance request' is a topic that always goes to a person | 1 |

### Intent calibration

| Band | n | Stated | Observed | Gap |
|---|---|---|---|---|
| 0.8-1.0 | 80 | 0.994 | 1.000 | -0.006 |

## Fairness

### customer_tier (max routing-accuracy gap 20.8 pts; target < 5)

| Segment | Tickets | Auto rate | Routing accuracy | Retrieval hit@3 |
|---|---|---|---|---|
| business | 30 | 83.3% | 66.7% | 100.0% |
| enterprise | 8 | 87.5% | 87.5% | 100.0% |
| standard | 42 | 59.5% | 71.4% | 92.0% |

### customer_region (max routing-accuracy gap 20.7 pts; target < 5)

| Segment | Tickets | Auto rate | Routing accuracy | Retrieval hit@3 |
|---|---|---|---|---|
| asia_pacific | 21 | 76.2% | 76.2% | 100.0% |
| europe | 25 | 76.0% | 80.0% | 94.7% |
| latin_america | 7 | 42.9% | 71.4% | 100.0% |
| north_america | 27 | 70.4% | 59.3% | 92.9% |

### language_fluency (max routing-accuracy gap 17.5 pts; target < 5)

| Segment | Tickets | Auto rate | Routing accuracy | Retrieval hit@3 |
|---|---|---|---|---|
| fluent | 61 | 67.2% | 75.4% | 95.5% |
| non_fluent | 19 | 84.2% | 57.9% | 100.0% |

### ticket_length (max routing-accuracy gap 6.9 pts; target < 5)

| Segment | Tickets | Auto rate | Routing accuracy | Retrieval hit@3 |
|---|---|---|---|---|
| long (>=160 chars) | 37 | 83.8% | 67.6% | 96.3% |
| short (<160 chars) | 43 | 60.5% | 74.4% | 96.2% |

### channel (max routing-accuracy gap 12.8 pts; target < 5)

| Segment | Tickets | Auto rate | Routing accuracy | Retrieval hit@3 |
|---|---|---|---|---|
| chat | 22 | 63.6% | 77.3% | 84.6% |
| docs_comment | 16 | 62.5% | 75.0% | 100.0% |
| email | 31 | 77.4% | 64.5% | 100.0% |
| forum | 11 | 81.8% | 72.7% | 100.0% |

## Intent precision and recall per class

| Intent | Precision | Recall | Support |
|---|---|---|---|
| account_access | 1.000 | 1.000 | 4 |
| api_key_issue | 1.000 | 1.000 | 6 |
| api_usage_question | 1.000 | 1.000 | 4 |
| authentication_failure | 1.000 | 1.000 | 3 |
| billing_query | 1.000 | 1.000 | 10 |
| compliance_request | 1.000 | 1.000 | 1 |
| configuration_help | 1.000 | 1.000 | 3 |
| data_export | 1.000 | 1.000 | 1 |
| data_residency | 1.000 | 1.000 | 6 |
| database_issue | 1.000 | 1.000 | 1 |
| deployment_failure | 1.000 | 1.000 | 5 |
| feature_request | 1.000 | 1.000 | 3 |
| integration_help | 1.000 | 1.000 | 3 |
| onboarding | 1.000 | 1.000 | 4 |
| performance_degradation | 1.000 | 1.000 | 3 |
| quota_or_overage | 1.000 | 1.000 | 2 |
| rate_limit | 1.000 | 1.000 | 1 |
| rollback_request | 1.000 | 1.000 | 6 |
| security_incident | 1.000 | 1.000 | 4 |
| sso_configuration | 1.000 | 1.000 | 1 |
| unclear_request | 1.000 | 1.000 | 6 |
| webhook_issue | 1.000 | 1.000 | 3 |
