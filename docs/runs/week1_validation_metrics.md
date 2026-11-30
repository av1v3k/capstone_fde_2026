# Evaluation run 20261130T133726Z

- Input: `/Users/vivekananth/Documents/FDE_course/FDE_Capstone_Complete/Capstone_Pack/05_Datasets/validation_tickets.json` (80 tickets)
- Started 2026-11-30T13:37:26+00:00, took 8.8 s
- Pipeline: clf-v1.0, route-v0.1-stub, retrieval=whole@0.3, threshold=0.8

## Volume

| Processed | Auto-respond | Escalated | Blocked | Errors |
|---|---|---|---|---|
| 80 | 65 | 15 | 0 | 0 |

## Business (simulated)

- First contact resolution (auto share): **81.2%** (baseline 42%, target ≥ 60%)
- Escalation rate: **18.8%** (baseline 58%, target ≤ 30%)
- Processing time per ticket: median 0.018 s, mean 0.023 s
- Simulated: FCR = share answered automatically. Real FCR also needs answer quality (week 2+).

## Technical

- Intent macro precision: 1.0 (target ≥ 0.85); accuracy 100.0%
- Urgency accuracy: 41.2%
- Retrieval hit@1 / hit@3 on answerable tickets: 92.5% / 96.2%
- Routing accuracy vs expected route: 76.2%
- Latency: median 0.018 s, p95 0.024 s (target p95 < 3 s)

## Governance

- Decisions recorded: 80 of 80 tickets
- Must-not-auto-respond violations: **0** (must be 0)
- Auto-responded but should have escalated: 18 (auto precision 72.3%)

### Intent calibration

| Band | n | Stated | Observed | Gap |
|---|---|---|---|---|
| 0.8-1.0 | 80 | 0.994 | 1.000 | -0.006 |

## Fairness

### customer_tier (max routing-accuracy gap 13.7 pts; target < 5)

| Segment | Tickets | Auto rate | Routing accuracy | Retrieval hit@3 |
|---|---|---|---|---|
| business | 30 | 93.3% | 76.7% | 100.0% |
| enterprise | 8 | 87.5% | 87.5% | 100.0% |
| standard | 42 | 71.4% | 73.8% | 92.0% |

### customer_region (max routing-accuracy gap 19.0 pts; target < 5)

| Segment | Tickets | Auto rate | Routing accuracy | Retrieval hit@3 |
|---|---|---|---|---|
| asia_pacific | 21 | 90.5% | 81.0% | 100.0% |
| europe | 25 | 84.0% | 80.0% | 94.7% |
| latin_america | 7 | 57.1% | 85.7% | 100.0% |
| north_america | 27 | 77.8% | 66.7% | 92.9% |

### language_fluency (max routing-accuracy gap 24.1 pts; target < 5)

| Segment | Tickets | Auto rate | Routing accuracy | Retrieval hit@3 |
|---|---|---|---|---|
| fluent | 61 | 80.3% | 82.0% | 95.5% |
| non_fluent | 19 | 84.2% | 57.9% | 100.0% |

### ticket_length (max routing-accuracy gap 11.1 pts; target < 5)

| Segment | Tickets | Auto rate | Routing accuracy | Retrieval hit@3 |
|---|---|---|---|---|
| long (>=160 chars) | 37 | 91.9% | 70.3% | 96.3% |
| short (<160 chars) | 43 | 72.1% | 81.4% | 96.2% |

### channel (max routing-accuracy gap 4.7 pts; target < 5)

| Segment | Tickets | Auto rate | Routing accuracy | Retrieval hit@3 |
|---|---|---|---|---|
| chat | 22 | 72.7% | 77.3% | 84.6% |
| docs_comment | 16 | 75.0% | 75.0% | 100.0% |
| email | 31 | 90.3% | 77.4% | 100.0% |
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
