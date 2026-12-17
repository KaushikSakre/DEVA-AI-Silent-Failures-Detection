"""Write a run's inputs, outputs and grades to one file for a person to check.

    python -m silentguard.evaluation.graders.human <run-id>

The file shows answer keys, so it is for people only. It is never given to the agent.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from silentguard.evaluation.datasets import dabench
from silentguard.evaluation.graders.code import grade_dabench, grade_dabench_numeric, unchecked_values
from silentguard.evaluation.records import StepRecord, TrialRecord, read_jsonl

# Where runs are saved.
RUNS = Path(__file__).resolve().parents[3] / "experiments" / "runs"


# Wrap text in a code block for the review file.
def _block(text: str) -> str:
    return "~~~\n" + text.strip() + "\n~~~"


# Build the review document: for each trial the question, answer, key, code that was run,
# both scores, and a blank line for the person's verdict.
def review_text(trials: list, steps: list, tasks: dict, gold: dict) -> str:
    rows, sections, official_passes, numeric_passes = [], [], 0, 0
    for trial in trials:
        task, key = tasks[trial.task_id], gold[trial.task_id]
        official, numeric = grade_dabench(trial, key), grade_dabench_numeric(trial, key)
        official_passes += official.result == "pass"
        numeric_passes += numeric.result == "pass"
        skipped = ", ".join(unchecked_values(trial.answer, key)) or "-"
        rows.append(f"| {trial.task_id} | {official.result} | {numeric.result} | {skipped} |")
        part = [f"## {trial.task_id} (trial {trial.trial})",
                f"Official: **{official.result}** {official.detail}. Numeric: **{numeric.result}**. "
                f"Not checked by any scorer: {skipped}.",
                f"Table: `{Path(task.files[0]).name}`",
                "**Input: question**", _block(task.question),
                "**Input: required format**", _block(task.answer_format),
                "**Output: agent answer**", _block(trial.answer or f"no answer ({trial.error})"),
                "**Answer key**", _block("\n".join(f"{name} = {value}" for name, value in key))]
        for step in steps:
            if (step.task_id, step.trial) == (trial.task_id, trial.trial):
                result = step.arguments.get("output", "") + (f"\nERROR: {step.error}" if step.error else "")
                part += [f"**Code run {step.step}** (rows {step.rows_before} -> {step.rows_after})",
                         _block(step.arguments.get("code", "")), "It printed:", _block(result)]
        part.append("**Your verdict** (agent right / agent wrong / key wrong / question unclear): ")
        sections.append("\n\n".join(part))
    head = [f"# Review of {len(trials)} answers",
            f"Official score: {official_passes}/{len(trials)}. Numeric score: {numeric_passes}/{len(trials)}.",
            "| Task | Official | Numeric | Not checked |\n|---|---|---|---|\n" + "\n".join(rows)]
    return "\n\n".join(head + sections) + "\n"


# Write review.md for a run. Refuses to overwrite a file that may hold a person's notes.
def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("run_id")
    parser.add_argument("--overwrite", action="store_true", help="replace a review file and any notes in it")
    args = parser.parse_args()
    folder = RUNS / args.run_id
    target = folder / "review.md"
    if target.exists() and not args.overwrite:
        raise SystemExit(f"{target} exists and may contain your notes; use --overwrite to replace it")
    tasks = {task.task_id: task for task in dabench.load_tasks()}
    step_file = folder / "steps.jsonl"
    text = review_text(read_jsonl(folder / "trials.jsonl", TrialRecord),
                       read_jsonl(step_file, StepRecord) if step_file.exists() else [],
                       tasks, dabench.load_gold())
    target.write_text(text, encoding="utf-8")
    print(f"wrote {target}")
    print("\n".join(text.splitlines()[:3]))


if __name__ == "__main__":
    main()
