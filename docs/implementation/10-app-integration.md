# 10 — App integration and write-up

Status: **class progress draft prepared, app integration pending**. Plan: [PLAN.md](../PLAN.md), phase 9. Needs: parts 07–09.

## Why
Lets a user see why a result was stopped or flagged, and lets others reproduce the work.

## Planned work
- Show the evidence log and breaker status in the Streamlit app
- Write reproduction instructions and have a second person follow them
- Write the report or paper
- Check licences before sharing anything

## Planned files
- `deva_ai/` (only after the baseline is captured)

## How we will know it works
A teammate regenerates one result table from a clean setup.

## What was done
2026-12-16. Prepared local coursework/BeyondTokens_Progress_16Dec2026.pdf and its PNG preview for class. The draft separates pilot grades, preliminary review and DEVA tool warnings so readers can check each claim.

## Results
Checked the rendered page, 41/50 passes in pilot-a0/summary.json, question 450 in trials.jsonl and the three warnings in trials_checked.jsonl. See records 05–07 for interpretation. No new run or submission.

## Still open
- Submission deadlines are not recorded

## Evidence appendix, 2026-12-16
Added seven browser screenshots of formatted local records to coursework/BeyondTokens_Progress_with_Screenshots.pdf. Pages 2–4 show the baseline and replay, the final successful step and grade for 450, and the synthetic probe plus written DEVA findings. Checked all rendered pages. The live app remains untested.

To verify the fresh date check, match baro_2015.csv to the input SHA-256 in pilot-a0/steps.jsonl. Strip column name whitespace and parse DATE TIME with pandas.to_datetime and errors='coerce'. On 8,736 rows, dayfirst=True produced 5,280 missing dates and dayfirst=False produced zero. The pilot logs were unchanged.
