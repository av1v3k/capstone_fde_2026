# Stage Five: Requirements Revision Log

*Forward Deployed AI Engineering · Capstone · Stage 5*

> **Status: not yet completed — cannot be filled honestly before the build.** This log records what the build and the first full validation run show was wrong in PRD v1.0. Filling it in now would mean inventing findings. Below is the scaffold plus the v1 assumptions to test, so the revision is a considered update when the run happens (sprint item B-16, end of week two).

## 1. Revision summary

| Field | Value |
|---|---|
| New version number | 2.0 |
| Date of revision | _[after first full validation run]_ |
| Who carried out the revision | _[you]_ |
| Who reviewed and agreed it | _[ ]_ |
| Number of requirements changed | _[ ]_ |
| Number of requirements added | _[ ]_ |
| Number of requirements removed | _[ ]_ |

## 2. The changes

| Requirement ID | What it said in version one | What it says now | What prompted the change | Agreed by |
|---|---|---|---|---|
| _[ ]_ | | | _[specific run result, e.g. metric + value]_ | |

## 3. Assumptions to check after the first run

Copied from PRD v1.0 §7. Fill "Did it hold?" from evidence only.

| Assumption from version one | Did it hold? | What you found instead | What you changed because of it |
|---|---|---|---|
| A-1 MiniLM retrieval finds the expected article for most answerable tickets, incl. non-fluent | | _check hit@3 by fluency_ | |
| A-2 Embedding classifier reaches ≥ 85% precision and is calibrated | | _check per-class precision, calibration table_ | |
| A-3 Must-not labels capture unsafe classes; billing/residency safe without commitments | | _review auto-answered billing/data tickets_ | |
| A-4 Free-tier LLM follows strict JSON with citations | | _parse-failure rate_ | |
| A-5 The 29 articles are current | | _not testable offline; note_ | |
| A-6 Validation resembles dev | | _compare dev vs validation metrics_ | |
| A-7 Resolution time is a fair effort proxy | | | |

## 4. What you decided not to change

| What looked wrong | Why you left it | What it would have cost to change | Revisit when? |
|---|---|---|---|
| | | | |

## 5. Reflection — write in your own words (assessed as your judgement)

| Question | Your answer |
|---|---|
| What did you most misunderstand about the problem when you wrote version one? | |
| Which piece of discovery work would have caught it earlier? | |
| What would you do differently if you started this project again on Monday? | |
| What is still uncertain, and what would you need to resolve it? | |
