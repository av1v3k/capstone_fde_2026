# Classifier report (held-out development split)

Model `clf-v1.0`: MiniLM embeddings → logistic regression, isotonic calibration (5-fold).
Train 375 / held-out 125 tickets, grouped by ticket text so near-duplicates never straddle the split.

- Intent macro precision: **0.983** (target ≥ 0.85)
- Intent accuracy: 0.968
- Urgency accuracy: 0.496

## Calibration (intent)

| Band | n | Stated confidence | Observed accuracy | Gap |
|---|---|---|---|---|
| 0.4-0.6 | 2 | 0.577 | 0.000 | +0.577 |
| 0.6-0.8 | 6 | 0.690 | 1.000 | -0.310 |
| 0.8-1.0 | 117 | 0.969 | 0.983 | -0.014 |

## Per-class intent report

```
                         precision    recall  f1-score   support

         account_access      1.000     1.000     1.000         9
          api_key_issue      1.000     0.500     0.667         4
     api_usage_question      1.000     1.000     1.000         1
 authentication_failure      1.000     1.000     1.000         5
          billing_query      1.000     1.000     1.000         5
     compliance_request      1.000     1.000     1.000         3
     configuration_help      1.000     1.000     1.000         3
            data_export      1.000     1.000     1.000         8
         data_residency      1.000     1.000     1.000         6
         database_issue      1.000     1.000     1.000         5
     deployment_failure      1.000     1.000     1.000         9
        feature_request      1.000     1.000     1.000         3
       integration_help      1.000     0.600     0.750         5
             onboarding      1.000     1.000     1.000         6
performance_degradation      0.750     1.000     0.857         6
       quota_or_overage      1.000     1.000     1.000         5
             rate_limit      1.000     1.000     1.000         6
       rollback_request      0.875     1.000     0.933        14
      security_incident      1.000     1.000     1.000         7
      sso_configuration      1.000     1.000     1.000         5
        unclear_request      1.000     1.000     1.000         4
          webhook_issue      1.000     1.000     1.000         6

               accuracy                          0.968       125
              macro avg      0.983     0.959     0.964       125
           weighted avg      0.974     0.968     0.965       125

```

## Urgency report

```
              precision    recall  f1-score   support

        high      0.529     0.474     0.500        38
         low      0.227     0.192     0.208        26
      medium      0.565     0.639     0.600        61

    accuracy                          0.496       125
   macro avg      0.441     0.435     0.436       125
weighted avg      0.484     0.496     0.488       125

```