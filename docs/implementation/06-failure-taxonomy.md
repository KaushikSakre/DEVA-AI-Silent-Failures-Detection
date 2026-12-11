# 06 — Failure taxonomy

Status: **not started**. Plan: [PLAN.md](../PLAN.md), phase 5. Needs: baseline runs for natural failures; injected faults can be built earlier.

## Why
A detector can only be measured against failures that are named and labelled.

## Planned work
- First do error analysis: read traces, note the first thing that went wrong, group and count ([evaluation-design.md](../evaluation-design.md), section 4)
- Define categories: wrong scope, wrong transformation, wrong calculation, wrong output, fabricated data
- Map DEVA defects P01–P14 onto them
- Mode A: collect natural failures from baseline runs
- Mode B: inject controlled faults and keep the clean twin of each
- Two people label the same sample; report Cohen's kappa

## Planned files
- `silentguard/evaluation/failures/`

## How we will know it works
Both failure sets are labelled, kept separate, and the labellers' agreement is reported.

## What was done
Nothing yet.

## Results
None yet.

## Still open
- Categories come from the selection document; confirm them against the RADAR paper

## First natural failure (Mode A), 2026-12-11
Run `pilot-a0`, task `dabench-450` (average wind speed per month). Verified by parsing the dates both ways.

| | |
|---|---|
| Agent code | `pd.to_datetime(..., dayfirst=True, errors='coerce')` |
| Truth | Dates are `MM/DD/YYYY`; the question wrongly says `YYYY-MM-DD` |
| Effect | 5,280 of 8,736 dates (60%) became empty and left the averages; others got the wrong month |
| Visible sign | None: no error, 12 believable monthly values |
| Check that would catch it | Count values turned empty by a conversion |

The saved step record does **not** show it: the row count stays 8,736. Operators must also record new missing values per column.

Possible second case, `dabench-743`: the answer names saved files, but no file was written (a made-up claim).

## DEVA on a real table (Mode A), 2026-12-11
`DES=+2006261.csv` from DABench: DEVA's preprocessing removed all 6 columns of 329 rows and reported success. The next tool then raised an error, so the pipeline does not finish silently, but the cleaning step itself does. Not yet tried through the live app. Details: [07](07-operators-and-checks.md).
