# Evaluation run 20261201T041737Z

- Input: `/Users/vivekananth/Documents/FDE_course/FDE_Capstone_Complete/Capstone_Pack/05_Datasets/validation_tickets.json` (80 tickets)
- Started 2026-12-01T04:17:37+00:00, took 238.9 s
- Pipeline: clf-v1.1, route-v1.0, guardrails-v1.0, retrieval=whole@0.3, intent floor=0.8, P(auto) threshold=0.65, models=google/gemma-4-31b-it:free → openrouter/free
- Model calls: {'calls': 35, 'cache_hits': 3, 'retries': 18, 'fallback_used': 16, 'failures': 4}

## Volume

| Processed | Auto-respond | Escalated | Blocked | Errors |
|---|---|---|---|---|
| 80 | 10 | 70 | 0 | 0 |

## Business (simulated)

- First contact resolution (auto share): **12.5%** (baseline 42%, target ≥ 60%)
- Escalation rate: **87.5%** (baseline 58%, target ≤ 30%)
- Processing time per ticket: median 0.019 s, mean 2.984 s
- Time to first reply for automatic answers: median 3.7 s, p95 34.2 s (baseline 8–12 h, target < 5 min)
- Simulated offline: FCR = share answered automatically with a grounded, guardrail-checked reply. Whether the customer's problem was actually solved needs the human review sample (week 4).

## Technical

- Intent macro precision: 1.0 (target ≥ 0.85); accuracy 100.0%
- Urgency accuracy: 41.2%
- Retrieval hit@1 / hit@3 on answerable tickets: 92.5% / 96.2%
- Routing accuracy vs expected route: 45.0%
- Latency: median 0.019 s, p95 20.544 s (target p95 < 3 s; includes free-tier model calls and rate-limit spacing)
- Drafts: 10, model unsure: 0, citations resolving to retrieved articles: 100.0% (target ≥ 95%), sent replies citing an expected article: 100.0%
- Models used for drafts: {'baidu/ernie-5.5-flash-preview:free': 4, 'nvidia/nemotron-3.5-super-vl:free': 4, 'recursive/flint-v1.0:free': 2}

## Governance

- Decisions recorded: 80 of 80 tickets
- Must-not-auto-respond violations: **0** (must be 0)
- Auto-responded but should have escalated: 3 (auto precision 70.0%)
- Guardrail activations: none
- Private data detected and blocked: 0; in sent replies: **0** (must be 0)
- Escalations with a complete hand-over packet: 100.0%
- Decision log: {'rows_by_stage': {'classification': 80, 'final': 80, 'generation': 10, 'ingest': 80, 'retrieval': 80, 'routing': 80, 'validation': 10}, 'final_actions': {'auto_respond': 10, 'escalate': 70}, 'tickets_with_final_decision': 80, 'reconciles': True}

### Why tickets were escalated

| Reason | Tickets |
|---|---|
| model provider unavailable, escalated with context | 50 |
| tickets like this usually need a person | 18 |
| no help article was relevant enough to answer from | 8 |
| 'unclear request' is a topic that always goes to a person | 6 |
| 'security incident' is a topic that always goes to a person | 4 |
| 'feature request' is a topic that always goes to a person | 3 |
| 'compliance request' is a topic that always goes to a person | 1 |

### Intent calibration

| Band | n | Stated | Observed | Gap |
|---|---|---|---|---|
| 0.8-1.0 | 80 | 0.994 | 1.000 | -0.006 |

## Fairness

### customer_tier (max routing-accuracy gap 27.4 pts; target < 5)

| Segment | Tickets | Auto rate | Routing accuracy | Retrieval hit@3 |
|---|---|---|---|---|
| business | 30 | 23.3% | 40.0% | 100.0% |
| enterprise | 8 | 0.0% | 25.0% | 100.0% |
| standard | 42 | 7.1% | 52.4% | 92.0% |

### customer_region (max routing-accuracy gap 33.3 pts; target < 5)

| Segment | Tickets | Auto rate | Routing accuracy | Retrieval hit@3 |
|---|---|---|---|---|
| asia_pacific | 21 | 9.5% | 38.1% | 100.0% |
| europe | 25 | 8.0% | 44.0% | 94.7% |
| latin_america | 7 | 14.3% | 71.4% | 100.0% |
| north_america | 27 | 18.5% | 44.4% | 92.9% |

### language_fluency (max routing-accuracy gap 3.1 pts; target < 5)

| Segment | Tickets | Auto rate | Routing accuracy | Retrieval hit@3 |
|---|---|---|---|---|
| fluent | 61 | 13.1% | 44.3% | 95.5% |
| non_fluent | 19 | 10.5% | 47.4% | 100.0% |

### ticket_length (max routing-accuracy gap 8.3 pts; target < 5)

| Segment | Tickets | Auto rate | Routing accuracy | Retrieval hit@3 |
|---|---|---|---|---|
| long (>=160 chars) | 37 | 13.5% | 40.5% | 96.3% |
| short (<160 chars) | 43 | 11.6% | 48.8% | 96.2% |

### channel (max routing-accuracy gap 30.2 pts; target < 5)

| Segment | Tickets | Auto rate | Routing accuracy | Retrieval hit@3 |
|---|---|---|---|---|
| chat | 22 | 4.5% | 45.5% | 84.6% |
| docs_comment | 16 | 12.5% | 62.5% | 100.0% |
| email | 31 | 19.4% | 32.3% | 100.0% |
| forum | 11 | 9.1% | 54.5% | 100.0% |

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
