# Two weeks to a DEVA evaluation paper

**Beyond Tokens · 15–28 December 2026 · Proposed study**

**Research question.** When DEVA says a transformation succeeded, can we still compute the same answer from its output? Can SilentGuard identify harmful changes while asking people to review fewer harmless ones?

Aim for a reproducible short empirical paper by Day 14. A suitable working title is *When successful preprocessing changes the answer: a case study of DEVA*. Keep the broader [project plan](PLAN.md) for the full system. The entropy monitor, typed operator suite and breaker still need implementation and separate evaluation. A warning alone cannot demonstrate prevention.

## What we can build on

| Existing evidence | How to use it |
|---|---|
| [DEVA probes](../reports/deva_failure_surface.md) reproduced 12 defects on constructed inputs. Two more came from code inspection. P10b was not reproduced. | Regression examples. Never divide this count by the number of probes to estimate real-world prevalence. P12 needs evidence about fitting and splits. |
| [Wrapped DEVA tools](implementation/07-operators-and-checks.md) finished on 29 of 30 training tables. All 29 triggered warnings. | Baseline review workload. We still need to establish which changes mattered. |
| On DES=+2006261.csv, cleaning reported success after dropping six of six columns. Feature engineering then failed. | A silent step defect and a visible pipeline failure. Count the pipeline once as non-delivery. |
| [A0 pilot](implementation/05-analyst-agent.md) scored 41/50 officially and 42/50 numerically. Local pilot-a0 files contain 67 step records, 50 trials and 50 grades. | Separate development example. A0 answers questions. DEVA transforms tables. The nine official misses need human review. |
| [A0 replay](implementation/06-failure-taxonomy.md) found 5,280 of 8,736 dates lost on task 450. Tasks 710 and 716 triggered warnings on extra headers. | Explain why row counts alone miss errors and why a conversion warning can be harmless. The check was designed after seeing 450. |

The [DEVA architecture](../reports/deva_architecture.md) and [data flow](../reports/deva_dataflow.md) show three distinct things to test. The tools change data, CSV handoffs can change types, and the app passes results through model text. The existing wrappers cover only part of that path. Keep separate results for tools, live app and A0.

## Study design to agree on Day 1

Use InfiAgent-DABench as a source of real tables and tasks. Its questions provide concrete reasons to preserve particular values. DEVA itself has no question interface. A separate offline evaluator will test whether the transformed table still supports a specified analysis. This measures usefulness for those tasks. Some changes, such as scaling, may be appropriate for other purposes.

| Local split | Tables | Questions | Purpose |
|---|---:|---:|---|
| Train | 30 | 180 | Develop the logger, rubric and checks. Includes previously inspected data. |
| Validation | 11 | 39 | Select one alert policy and freeze it. |
| Test | 11 | 38 | One locked evaluation. Publish counts even if inconclusive. |

Counts come from grouping the local split files by file_name. These are project splits of the public dev release. Check filenames and hashes for overlap before running. Run each distinct table once per deterministic configuration. Several questions can depend on a single table. **Eleven test tables are the main limit on the strength of the evidence.**

### Establish harm independently of alerts

1. Before seeing transformed outputs, the evaluation team lists all questions and writes a small deterministic reference calculation for each eligible question. Start with counts, means, grouped totals and dates. Specify required columns, units, filters, rounding and tolerance. Require an unambiguous calculation on the raw file. Record exclusions and reasons before opening results. Keep tasks with disputed keys in an audit file.
2. Compute the reference on an unchanged copy. Check the answer against the question, data and key offline. A second person verifies the calculation. Never pass these calculations, keys or labels to DEVA or the detector.
3. Apply the same calculation to successively saved outputs, including the CSV reload. Allow only documented column mappings and reversible conversions available to the recipient. Record the first stage where the answer changes. If units or columns cannot be recovered, mark the task unsupported. A missing column alone does not establish a plausible wrong answer.
4. Reviewers see the task and evidence with alerts hidden. Label each delivered result as preserved, plausible wrong, visibly invalid, unsupported or uncertain. A plausible wrong result must be usable in form, wrong beyond tolerance, and returned without an execution failure or explicit failure message in the original path. Record expected and observed values, evidence and alternative explanations. Track later recovery separately.
5. Label all test cases independently twice. Save both labels, raw agreement, disagreements and adjudication. Leave unresolved cases uncertain. Include unflagged successes. A failed tool, timeout or absent output is non-delivery. An evaluator bug is a measurement problem and must be logged separately.

**Example.** If a group originally contains 10 orders totalling 500 and a duplicate-removal step leaves nine totalling 450, first verify that the repeated order was legitimate. If it was, 450 is a plausible wrong total. If that cannot be established, mark it uncertain. This is an illustration, not a measured result.

### Compare checks on exactly the same traces

- **Mode A, natural.** No injected changes. Compare no alerts, the current any-failed-check policy and one proposed stricter policy. Start with severe events such as losing all columns or a large share of previously valid dates. Log all lower-severity warnings. Pick thresholds using train and validation only. Prefer fewer false alarms at equal recall. If validation has no positives, freeze the training rule and disclose that limitation.
- **Mode B, injected.** In a separate folder create at least 12 matched pairs across date loss, dropped rows and merged categories. Change one thing per copy, keep the clean twin and seed, and verify the intended effect independently. Use fresh variants unseen during rule development. Report ineffective injections separately. A clean twin may already have a natural issue. Credit detection only for a new relevant alert at the affected step.
- Apply every policy without changing the underlying output. For a task-level comparison, assign the table's alert to every eligible question on it. State that table alerts cannot localise a specific question. Also count how often the relevant alert appeared at the first harmful step. No policy may consult the reference calculation.

## What the team needs to log

Use [records.py](../silentguard/evaluation/records.py) and the [runner](../silentguard/evaluation/runner.py) as starting points. The A0 runner already saves JSON Lines, one record per line. Build a separate DEVA collector around [the wrappers](../silentguard/operators/deva.py). The following is a proposed layout under experiments/runs/<run-id>/.

| File | Capture |
|---|---|
| config.json and manifest.jsonl | Commit, original DEVA hashes, package versions, mode, split, seed, table ID and hash, planned trials, policy version, model and prompt settings if used. Include failed attempts. |
| steps.jsonl and evidence.jsonl | Run, table, trial and step IDs, stage, parameters, start time, duration, success message or error, input/output hashes, row and column counts, removed columns, type changes, new missing values per column, merges, check result and severity. Record unavailable evidence explicitly. |
| artifacts/ | Local immutable copies of permitted intermediate CSVs, before/after reload schemas, tool output and redacted app traces. Link by hash. Counts alone cannot reproduce a changed average. |
| trials.jsonl | One terminal record per attempted table trial, including delivery, errors, warnings, elapsed time and tokens where applicable. Record retries separately. |
| offline/ | Question-to-table map, reference scripts, expected and observed results by stage, exclusions, reviewer decisions and adjudicated labels. Store outside runtime access. |
| analysis/ | Versioned scripts, per-policy predictions, metric tables, figures and a list of all cases behind each number. |

Reuse existing fields where possible. Put new evidence in a linked file until the schema supports it. Keep raw inputs unchanged. Never expose processed split CSVs to the runtime because they contain answers. Strip secrets, prompts containing private data and sensitive rows from shared logs. Share scripts, hashes and permitted summaries. Check licences before releasing data.

**Daily integrity check.** Compare planned and attempted IDs. Detect duplicate IDs, orphan steps, missing terminal records and broken hashes. Verify that a teammate can reconstruct one alert and one unflagged result without calling a model. Preserve failed runs and give reruns new IDs.

## Fourteen-day schedule

Assign one lead each for engineering (E), independent evaluation (V) and analysis and writing (W). These are roles that can be shared. Reserve two reviewers for Days 5 and 10. Keep a daily record of runs, blockers and decisions.

| Day | Lead | Work and end-of-day evidence |
|---|---|---|
| 1 · Dec 15 | All | Agree on the question, definitions and time budget. Verify hashes and splits. Check app dependencies and provider access without running the app. Save the protocol and environment inventory. |
| 2 · Dec 16 | E + V | Run the unit suite and inspect existing probes. Trace a clean and a failing training file through both tools and CSV reloads. V drafts the reference template. W starts the introduction and related-work matrix. |
| 3 · Dec 17 | E | Build the DEVA collector. Save a successful run, a crash and a resumed run. Demonstrate complete logs and identical outputs with logging on and off. |
| 4 · Dec 18 | E + V | Collect all 30 training tables. Reconcile differences from the earlier 29 completions. V prepares calculations on training questions and records time per case. |
| 5 · Dec 19 | V | Two people independently review ten training cases including quiet successes. Resolve rubric differences. Write one example per observed cause. Set a feasible eligibility rule before seeing test outcomes. |
| 6 · Dec 20 | E + W | Implement severity and replay. Build and test the injection generator on development copies. W drafts methods and a diagram of the evidence flow. |
| 7 · Dec 21 | All | Run validation on 11 tables. Choose one policy. Freeze code, thresholds, exclusions, metrics, seeds, injection recipes and live-app sample in a dated commit. |
| 8 · Dec 22 | V | Complete and verify offline references for eligible test questions without seeing DEVA outputs. Publish the coverage manifest internally. Confirm runtime isolation. |
| 9 · Dec 23 | E | Run locked Mode A on all 11 test tables. Save all outcomes. Run Mode B separately. Seal traces and hide policy predictions from reviewers. |
| 10 · Dec 24 | V | Double-label test outcomes and verify pair effects. Save agreement and reasons for disagreements before revealing alerts. |
| 11 · Dec 25 | W | Join labels and predictions. Generate result tables, intervals, first-failure chart and false-alarm examples. Audit every denominator. |
| 12 · Dec 26 | E + V | Run the unchanged live DEVA app last, per D23. Use three preselected training tables covering a control, a warning and the known crash, three fresh trials each if available. Save stage messages, output hashes and final display. |
| 13 · Dec 27 | W | Finish results, two trace walkthroughs, limitations and abstract. A second teammate rebuilds tables from saved files and checks every number in the draft. |
| 14 · Dec 28 | All | Review claims against evidence. Package the manuscript, reproducibility instructions, versions, scripts, sanitised examples and unresolved issues. Decide whether the evidence supports submission or a pilot report. |

**If blocked.** Keep deva_ai/ unchanged. If CrewAI, Streamlit, compatible provider credentials or machine policy prevent live execution, document the exact blocker and scope the paper to wrapped tools. A Groq pilot does not establish that the original app can run. If time is short, drop extra A0 calls and additional fault families first. Keep the clean controls, blind review and test split. If natural errors are rare, publish counts and case studies without claiming general detection performance.

## Results to put in the paper

| Table | Computation |
|---|---|
| 1. Execution and coverage | By split, list attempted tables, completed tables, non-deliveries / attempts, eligible questions / all questions and exclusions by reason. Show stage failures even if a later tool crashes. |
| 2. Natural harm | Among eligible questions on delivered tables, show all five outcome counts. Report confirmed plausible wrong / all eligible delivered questions, plus confirmed plausible wrong / all eligible attempts. Show unsupported and uncertain counts alongside. Separately count tables with at least one confirmed case. |
| 3. Alert trade-off | On preserved versus plausible-wrong cases only, show TP, FP, TN, FN, precision TP/(TP+FP), recall TP/(TP+FN) and false-positive rate FP/(FP+TN). Report alerted tables / completed tables, missed cases and extra logging time on paired training runs. |
| 4. Injection sensitivity | Per family, list attempted pairs, verified harmful injections, newly detected / verified harmful, and clean-twin alerts / clean twins. Keep separate from Table 3. |
| 5. Live feasibility, if run | Per input and trial, show completion, divergence from the tool trace, visible warnings, latency and tokens if available. Describe this selected sample as a demonstration. |

Show numerators and denominators. Use “undefined” for zero denominators. Compare policies on paired cases. For exploratory 95% intervals resample whole tables with their questions and both predictions together, 2,000 draws with seed 42. Report undefined draws. The existing task-level bootstrap needs adapting for this. With few tables, emphasise raw counts and avoid strong significance claims. If a rule misses half the errors while reducing alerts, report both effects.

## Writing and release checklist

- [ ] Explain the DEVA path and the distinction between silent steps, silent downstream answers and non-delivery. Include a diagram from [the data-flow report](../reports/deva_dataflow.md).
- [ ] Use [the literature notes](literature.md) to compare RADAR's runtime checks, AutoVal's batch validation and Data Interpreter's question answering. Explain how label auditing affects interpretation. Verify primary papers and recent related work before claiming novelty. Their published scores use different tasks and systems.
- [ ] Keep the six-dataset roadmap. Defer the Flights count discrepancy, missing DA-Code inputs, partial KramaBench lake and limited DABStep labels to the broader study. Do not claim a six-dataset result or an entropy contribution.
- [ ] Give one trace where an alert matters and one where it does not, if observed. Include the raw calculation, first changed step, output and reviewer reasoning. Document any test-time fixes and mark affected results exploratory.
- [ ] Provide a clean-environment run guide. Start with `python -m unittest discover -s tests -t .`. Add the actual collection and analysis commands once built. Check that a second person regenerates every table and figure without API access.
- [ ] Reconcile the final draft with [evaluation design](evaluation-design.md), [architecture](evaluation-architecture.md) and [experiment record](implementation/09-experiments.md). List deviations from the longer A0–A4 comparison explicitly.

**Ready for review** means every quantitative claim can be traced to a saved run, independent label and analysis script, with limitations visible. If references or logs are incomplete, deliver the protocol and verified cases as a pilot and identify exactly what evidence is missing.
