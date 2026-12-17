"""DABStep adapter. Only the 10 dev tasks have public answers, so only they can be graded here."""
from __future__ import annotations

import json
from pathlib import Path

from silentguard.evaluation.records import Task

# Where the raw DABStep files are.
BENCHMARK = "dabstep"
DATA = Path(__file__).resolve().parents[3] / "raw" / "DABStep"


# Name each task like "dabstep-5".
def task_id(number) -> str:
    return f"dabstep-{number}"


# Read the dev tasks.
def _dev(data: Path) -> list:
    with (data / "tasks" / "dev.jsonl").open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


# Build the tasks. No answers are included.
def load_tasks(data: Path = DATA) -> list:
    """The dev tasks without their answers. Every task may use any of the context files."""
    files = sorted(str(path) for path in (data / "context").iterdir() if path.is_file())
    if not files:
        raise FileNotFoundError(f"no context files in {data / 'context'}")
    return [Task(task_id=task_id(row["task_id"]), benchmark=BENCHMARK, question=row["question"],
                 files=files, answer_format=row["guidelines"], metadata={"level": row["level"]})
            for row in _dev(data)]


# Load the answer keys. Only graders call this.
def load_gold(data: Path = DATA) -> dict:
    """Answer keys, for graders only: {task_id: answer text}."""
    return {task_id(row["task_id"]): row["answer"] for row in _dev(data)}
