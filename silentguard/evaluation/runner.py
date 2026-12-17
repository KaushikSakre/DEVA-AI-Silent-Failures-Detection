"""Run the agent over tasks, save records, then grade them. Safe to stop and run again.

    python -m silentguard.evaluation.runner --run-id pilot-a0 --split train --limit 20
"""
from __future__ import annotations

import argparse
import json
import random
import subprocess
from datetime import date
from pathlib import Path

from silentguard.agent.analyst import PROMPT_VERSION, solve
from silentguard.agent.llm import GroqClient, LLMError
from silentguard.evaluation.datasets import dabench
from silentguard.evaluation.graders.code import grade_dabench
from silentguard.evaluation.metrics import summarize
from silentguard.evaluation.records import RunConfig, TrialRecord, append_jsonl, read_jsonl

# Project folder, and where every run saves its files.
ROOT = Path(__file__).resolve().parents[2]
RUNS = ROOT / "experiments" / "runs"


# Short git commit id of the code used ("-dirty" if it has unsaved changes), stored with the run.
def _commit() -> str:
    def git(*args):
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    commit = git("rev-parse", "--short", "HEAD") or "unknown"
    return commit + ("-dirty" if git("status", "--porcelain", "--", "silentguard") else "")


# Pick `limit` tasks. Sorting first and using a fixed seed gives the same tasks every time.
def sample(tasks: list, limit: int | None, seed: int) -> list:
    tasks = sorted(tasks, key=lambda task: task.task_id)
    return tasks if limit is None or limit >= len(tasks) else random.Random(seed).sample(tasks, limit)


# Ask the agent every question not yet answered, saving each result straight away.
# That is why a stopped run can be restarted.
def run(folder: Path, config: RunConfig, tasks: list, client, trials: int, max_steps: int,
        report=print) -> list:
    """Run every (task, trial) not yet recorded. Returns all trial records."""
    folder.mkdir(parents=True, exist_ok=True)
    # A restarted run must use the same settings, otherwise results would be mixed.
    config_file = folder / "config.json"
    if config_file.exists():
        saved = json.loads(config_file.read_text(encoding="utf-8"))
        for name in ("configuration", "model", "prompt_version", "settings"):
            if saved[name] != config.to_dict()[name]:
                raise ValueError(f"run '{config.run_id}' was started with a different {name}; "
                                 "use a new run id")
    else:
        config_file.write_text(json.dumps(config.to_dict(), indent=2), encoding="utf-8")

    trial_file = folder / "trials.jsonl"
    records = read_jsonl(trial_file, TrialRecord) if trial_file.exists() else []
    # Questions already answered (skipped on a restart).
    done = {(r.task_id, r.trial) for r in records}
    for trial in range(1, trials + 1):
        for task in tasks:
            if (task.task_id, trial) in done:
                continue
            record, steps = solve(task, client, config.run_id, trial, max_steps)
            for step in steps:
                append_jsonl(folder / "steps.jsonl", step)
            append_jsonl(trial_file, record)
            records.append(record)
            report(f"{task.task_id} trial {trial}: {'answered' if record.delivered else 'no answer'}, "
                   f"{len(steps)} code runs, {record.tokens} tokens, {record.seconds:.0f} s")
    return records


# Mark every saved answer against the answer key. This is the only place keys are used.
def grade(folder: Path, records: list, gold: dict) -> list:
    """Rebuild grades.jsonl from the saved trials. The only place answer keys are used."""
    grades = [grade_dabench(record, gold[record.task_id]) for record in records]
    (folder / "grades.jsonl").unlink(missing_ok=True)
    for item in grades:
        append_jsonl(folder / "grades.jsonl", item)
    return grades


# Command-line entry: run the agent, grade it, write summary.json.
def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--split", default="train", choices=("train", "validation", "test"))
    parser.add_argument("--limit", type=int, default=20)
    parser.add_argument("--trials", type=int, default=1)
    parser.add_argument("--model", default="openai/gpt-oss-120b")
    parser.add_argument("--max-steps", type=int, default=8)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    folder = RUNS / args.run_id
    config = RunConfig(
        run_id=args.run_id, configuration="A0", model=args.model, prompt_version=PROMPT_VERSION,
        reference_date=date.today().isoformat(), code_commit=_commit(),
        settings={"benchmark": dabench.BENCHMARK, "split": args.split, "limit": args.limit,
                  "seed": args.seed, "max_steps": args.max_steps, "temperature": 0.0,
                  "reasoning_effort": "medium", "provider": "groq"})
    tasks = sample(dabench.load_tasks(args.split), args.limit, args.seed)
    try:
        run(folder, config, tasks, GroqClient(args.model), args.trials, args.max_steps,
            report=lambda line: print(line, flush=True))
    except LLMError as exc:
        print(f"STOPPED: {exc}")

    trial_file = folder / "trials.jsonl"
    if not trial_file.exists():
        raise SystemExit("no trials were recorded")
    records = read_jsonl(trial_file, TrialRecord)
    summary = summarize(records, grade(folder, records, dabench.load_gold()))
    summary["tokens"] = sum(record.tokens for record in records)
    (folder / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"\n{len(records)} of {len(tasks) * args.trials} planned trials recorded in {folder}")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
