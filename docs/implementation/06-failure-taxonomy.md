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
