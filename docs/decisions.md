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
