# 01 — DEVA analysis and baseline

Status: analysis done; live baseline not run.

## What was done
- Read the DEVA source and described its [architecture](../../reports/deva_architecture.md), [data flow](../../reports/deva_dataflow.md) and [failure surface](../../reports/deva_failure_surface.md).
- Recorded SHA-256 hashes of the original files.
- Ran the unmodified tools on small synthetic inputs, with `crewai`'s tool base class replaced by a stand-in.

## Why
We need to know how the starting system fails before building something to catch failures, and to keep a "before" system for comparison.

## Files
- `experiments/deva_probe.py`
- `experiments/logs/deva_probe_results.json`
- `experiments/baseline/deva_original_manifest.json`

## How to check
```
python -P experiments/deva_probe.py
```
It overwrites the results file.

## Results
12 defects reproduced by running the tools, 2 more established by reading the code, 1 hypothesis (P10b) not reproduced. Examples: a column named `paid_amount` is dropped because its name contains "id"; clipping changed a column total by 64.7%.

These are synthetic probes. They are not a failure rate.

## Still open
- Evidence check on 2026-12-16 for the class appendix confirmed why the raw positive count differs from the 12 reproductions. Inspect P12 and P13 in experiments/deva_probe.py. P12 uses a fixed True and P13 tests one flag name. The broader findings rely on source review. P10b reported the correct shape. No probe log was overwritten.
- No live run with a language model (no key, packages not installed).
- LLM-side risks (misreported results, wrong paths, ignored errors) are untested.
- The manifest includes files such as `README.md` that were changed on 2026-12-11; the `deva_ai/` hashes are the ones that matter.
