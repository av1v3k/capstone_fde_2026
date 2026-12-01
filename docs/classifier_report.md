# Classifier report (grouped 4-fold cross-validation on development tickets)

Model `clf-v1.1`: MiniLM embeddings → logistic regression, isotonic calibration. Three heads: intent, urgency, route. 500 tickets; each predicted by a model that never saw its text.

- Intent macro precision: **0.960** (target ≥ 0.85)
- Intent accuracy: 0.958
- Urgency accuracy: 0.512 (not predictable from text; see docs/decisions.md D-04)

## Routing threshold sweep

Rule: auto-answer only if intent is not a must-not topic, intent confidence ≥ 0.8, and P(auto) ≥ T. Chosen T = lowest cost, where a wrong automatic answer costs 3× a ticket escalated unnecessarily.

| T | Auto rate | Auto precision | Wrongly auto-answered | Auto-answerable but escalated | Cost |
|---|---|---|---|---|---|
| 0.3 | 73.8% | 74.3% | 95 | 37 | 322 |
| 0.35 | 72.8% | 74.7% | 92 | 39 | 315 |
| 0.4 | 72.2% | 74.8% | 91 | 41 | 314 |
| 0.45 | 70.4% | 75.6% | 86 | 45 | 303 |
| 0.5 | 69.0% | 76.5% | 81 | 47 | 290 |
| 0.55 | 66.8% | 76.6% | 78 | 55 | 289 |
| 0.6 | 64.8% | 76.5% | 76 | 63 | 291 |
| **0.65** | 61.8% | 77.0% | 71 | 73 | 286 |
| 0.7 | 49.8% | 76.7% | 58 | 120 | 294 |
| 0.75 | 38.0% | 77.4% | 43 | 164 | 293 |
| 0.8 | 12.0% | 83.3% | 10 | 261 | 291 |
| 0.85 | 4.4% | 77.3% | 5 | 294 | 309 |
| 0.9 | 1.4% | 71.4% | 2 | 306 | 312 |
| 0.95 | 0.4% | 50.0% | 1 | 310 | 313 |

**Chosen threshold: 0.65** → auto rate 61.8%, auto precision 77.0%.

**What this shows:** no threshold reaches 90% auto precision from ticket text alone. Of the 413 tickets that are not must-not topics, 75.3% are labelled auto-respond, and the route head barely improves on that base rate: whether the articles can answer a particular ticket is not visible in its wording. The threshold is therefore a first gate only. The second gate is the grounded draft: the model must find the answer in the retrieved articles (or say it is unsure), and the grounding guardrail must confirm it. See docs/decisions.md D-07.

## Calibration: intent confidence (cross-validated)

| Band | n | Stated | Observed | Gap |
|---|---|---|---|---|
| 0.4-0.6 | 15 | 0.514 | 0.400 | +0.114 |
| 0.6-0.8 | 37 | 0.725 | 0.892 | -0.166 |
| 0.8-1.0 | 448 | 0.971 | 0.982 | -0.011 |

## Calibration: P(auto)

| Band | n | Stated | Observed | Gap |
|---|---|---|---|---|
| 0.0-0.2 | 52 | 0.041 | 0.077 | -0.036 |
| 0.2-0.4 | 37 | 0.315 | 0.135 | +0.180 |
| 0.4-0.6 | 51 | 0.512 | 0.471 | +0.041 |
| 0.6-0.8 | 298 | 0.731 | 0.758 | -0.027 |
| 0.8-1.0 | 62 | 0.858 | 0.839 | +0.020 |

## Per-class intent report

```
                         precision    recall  f1-score   support

         account_access      0.833     0.909     0.870        22
          api_key_issue      0.846     0.611     0.710        18
     api_usage_question      1.000     0.875     0.933        24
 authentication_failure      0.947     0.900     0.923        20
          billing_query      0.923     1.000     0.960        24
     compliance_request      1.000     0.923     0.960        26
     configuration_help      1.000     1.000     1.000        17
            data_export      0.906     1.000     0.951        29
         data_residency      1.000     1.000     1.000        29
         database_issue      1.000     1.000     1.000        26
     deployment_failure      1.000     1.000     1.000        27
        feature_request      0.909     1.000     0.952        20
       integration_help      1.000     0.905     0.950        21
             onboarding      1.000     1.000     1.000        22
performance_degradation      0.885     1.000     0.939        23
       quota_or_overage      1.000     0.913     0.955        23
             rate_limit      1.000     0.923     0.960        13
       rollback_request      0.933     1.000     0.966        28
      security_incident      1.000     1.000     1.000        26
      sso_configuration      0.929     1.000     0.963        26
        unclear_request      1.000     1.000     1.000        15
          webhook_issue      1.000     1.000     1.000        21

               accuracy                          0.958       500
              macro avg      0.960     0.953     0.954       500
           weighted avg      0.960     0.958     0.957       500

```