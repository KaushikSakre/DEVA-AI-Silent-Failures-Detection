"""Rerun the code saved in a finished run with the checks on, and see which answers get a warning.

    python -m silentguard.evaluation.replay <run-id>

No model is called. The answers are the saved ones; only the warnings are new. This equals the
warning-only configuration, because a warning does not change what the agent does.
"""
from __future__ import annotations

import argparse
import dataclasses
import json

from silentguard.agent.sandbox import run_code
from silentguard.checks.rules import conversion_losses, warnings_of
from silentguard.evaluation.datasets import dabench
from silentguard.evaluation.graders.code import grade_dabench
from silentguard.evaluation.metrics import summarize
from silentguard.evaluation.records import StepRecord, TrialRecord, append_jsonl, read_jsonl
from silentguard.evaluation.runner import RUNS


# For every saved trial, rerun its saved code and collect warnings. Returns the trials with
# warned=True/False, the warning notes, and how many reruns printed something different.
def replay(trials: list, steps: list, tables: dict, report=print) -> tuple:
    """Return (trials marked as warned or not, {(task, trial): [warning notes]}, differing outputs)."""
    marked, notes, differing = [], {}, 0
    for trial in trials:
        found = []
        for step in steps:
            if (step.task_id, step.trial) != (trial.task_id, trial.trial):
                continue
            # Rerun the same code on the same table.
            done = run_code(step.arguments["code"], tables[trial.task_id])
            # Count reruns whose printed output differs from the saved one (should be 0).
            differing += done["output"] != step.arguments.get("output", "")
            found += [f"step {step.step}: {w.note}" for w in
                      warnings_of([conversion_losses(done["conversions"])])]
        # Same trial as before; only the `warned` flag is new.
        marked.append(dataclasses.replace(trial, warned=bool(found)))
        if found:
            notes[(trial.task_id, trial.trial)] = found
            report(f"WARNING {trial.task_id}: {found[0]}")
    return marked, notes, differing


# Load a saved run, replay it, grade it, and write summary_checked.json.
def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("run_id")
    args = parser.parse_args()
    folder = RUNS / args.run_id
    trials = read_jsonl(folder / "trials.jsonl", TrialRecord)
    steps = read_jsonl(folder / "steps.jsonl", StepRecord)
    tables = {task.task_id: task.files[0] for task in dabench.load_tasks()}
    marked, notes, differing = replay(trials, steps, tables)

    (folder / "trials_checked.jsonl").unlink(missing_ok=True)
    for trial in marked:
        append_jsonl(folder / "trials_checked.jsonl", trial)
    # Answer keys are loaded only now, after all warnings were decided.
    gold = dabench.load_gold()  # read only now: the checks above never saw it
    summary = summarize(marked, [grade_dabench(t, gold[t.task_id]) for t in marked])
    summary["warned_tasks"] = sorted(task for task, _ in notes)
    summary["code_runs"] = len(steps)
    summary["outputs_different_on_rerun"] = differing
    (folder / "summary_checked.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
