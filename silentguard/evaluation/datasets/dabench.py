"""InfiAgent-DABench adapter. Tasks and answer keys are loaded by separate functions."""
from __future__ import annotations

import csv
import json
from pathlib import Path

from silentguard.evaluation.records import Task

# Where the raw benchmark files and our train/validation/test split files are.
BENCHMARK = "infiagent-dabench"
ROOT = Path(__file__).resolve().parents[3]
DATA = ROOT / "raw" / "InfiAgent_DABench"
SPLITS = ROOT / "processed" / "InfiAgent-DABench"


# Name each task like "dabench-450".
def task_id(number) -> str:
    return f"dabench-{number}"


# Read a JSONL file into a list of dicts.
def _lines(path: Path) -> list:
    with path.open(encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


# Which task ids belong to train, validation or test.
def split_ids(split: str, splits: Path = SPLITS) -> set:
    """Ids in one of our splits. Only the id column is used: the same file also holds answers."""
    with (splits / f"{split}.csv").open(encoding="utf-8", newline="") as handle:
        return {task_id(row["id"]) for row in csv.DictReader(handle)}


# Build the tasks (question + table path). No answers are included.
def load_tasks(split: str | None = None, data: Path = DATA, splits: Path = SPLITS) -> list:
    """Tasks without answer keys. split: None (all), 'train', 'validation' or 'test'."""
    wanted = None if split is None else split_ids(split, splits)
    tasks = []
    for row in _lines(data / "da-dev-questions.jsonl"):
        if wanted is not None and task_id(row["id"]) not in wanted:
            continue
        table = data / "da-dev-tables" / row["file_name"]
        if not table.is_file():
            raise FileNotFoundError(f"table for {task_id(row['id'])} is missing: {table}")
        tasks.append(Task(
            task_id=task_id(row["id"]),
            benchmark=BENCHMARK,
            question=row["question"] + "\n\nConstraints: " + row["constraints"],
            files=[str(table)],
            answer_format=row["format"],
            metadata={"level": row["level"], "concepts": row["concepts"]},
        ))
    return tasks


# Load the answer keys. Only graders call this.
def load_gold(data: Path = DATA) -> dict:
    """Answer keys, for graders only: {task_id: [[name, value], ...]}."""
    return {task_id(row["id"]): row["common_answers"] for row in _lines(data / "da-dev-labels.jsonl")}
