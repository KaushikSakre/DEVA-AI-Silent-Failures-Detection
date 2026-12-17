"""Record types for evaluation runs. Format: docs/evaluation-architecture.md, section 5.

A task never carries its answer key: keys are loaded separately and only graders see them.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field, fields
from pathlib import Path

# Allowed values: a check or grade is pass, fail, or na (cannot be decided).
# The circuit breaker can stop a run, try a repair, or refuse to answer.
RESULTS = ("pass", "fail", "na")
BREAKER_ACTIONS = ("stop", "repair", "refuse")


# Raised when a record is malformed. The small helpers below validate one field each.
class RecordError(ValueError):
    """A record is malformed."""


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise RecordError(message)


def _text(value, name: str) -> None:
    _require(isinstance(value, str) and value.strip() != "", f"{name} must be a non-empty string")


def _count(value, name: str, minimum: int = 0) -> None:
    _require(type(value) is int and value >= minimum, f"{name} must be an integer >= {minimum}")


def _optional_count(value, name: str) -> None:
    if value is not None:
        _count(value, name)


def _seconds(value) -> None:
    _require(type(value) in (int, float) and value >= 0, "seconds must be a number >= 0")


# Base class: every record can be built from a dict (a JSON line) and turned back into one.
class Record:
    """Shared construction from a dict. Unknown or missing fields are errors."""

    @classmethod
    def from_dict(cls, data: dict):
        _require(isinstance(data, dict), f"{cls.__name__} must be built from an object")
        unknown = set(data) - {f.name for f in fields(cls)}
        _require(not unknown, f"{cls.__name__} has unknown fields: {sorted(unknown)}")
        try:
            return cls(**data)
        except TypeError as exc:
            raise RecordError(f"{cls.__name__}: {exc}") from None

    def to_dict(self) -> dict:
        return asdict(self)


# One question to answer. It never carries the answer key; that is loaded separately for graders only.
@dataclass
class Task(Record):
    task_id: str
    benchmark: str
    question: str
    files: list
    answer_format: str = ""
    metadata: dict = field(default_factory=dict)

    def __post_init__(self):
        _text(self.task_id, "task_id")
        _text(self.benchmark, "benchmark")
        _text(self.question, "question")
        _require(isinstance(self.files, list), "files must be a list")
        forbidden = {"gold", "answer", "answers", "answer_values", "common_answers"} & set(self.metadata)
        _require(not forbidden, f"a task must not carry answer keys: {sorted(forbidden)}")


# Settings of one run (model, prompt version, code commit). Saved so a run can be reproduced.
@dataclass
class RunConfig(Record):
    run_id: str
    configuration: str
    model: str
    prompt_version: str
    reference_date: str
    code_commit: str
    settings: dict = field(default_factory=dict)

    def __post_init__(self):
        for name in ("run_id", "configuration", "model", "prompt_version", "reference_date", "code_commit"):
            _text(getattr(self, name), name)


# Result of one rule: pass, fail or na, with a short note.
@dataclass
class CheckResult(Record):
    name: str
    result: str
    note: str = ""

    def __post_init__(self):
        _text(self.name, "name")
        _require(self.result in RESULTS, f"check result must be one of {RESULTS}")


# One step an agent took (for example one piece of Python): sizes before/after, errors, checks, cost.
@dataclass
class StepRecord(Record):
    run_id: str
    task_id: str
    trial: int
    step: int
    operator: str
    ok: bool
    arguments: dict = field(default_factory=dict)
    input_hashes: list = field(default_factory=list)
    rows_before: int | None = None
    rows_after: int | None = None
    columns_before: int | None = None
    columns_after: int | None = None
    type_changes: list = field(default_factory=list)
    error: str | None = None
    checks: list = field(default_factory=list)
    tokens: int = 0
    seconds: float = 0.0

    def __post_init__(self):
        _text(self.run_id, "run_id")
        _text(self.task_id, "task_id")
        _text(self.operator, "operator")
        _count(self.trial, "trial", 1)
        _count(self.step, "step", 1)
        _require(type(self.ok) is bool, "ok must be true or false")
        _require(self.ok or bool(self.error), "a failed step needs an error message")
        for name in ("rows_before", "rows_after", "columns_before", "columns_after"):
            _optional_count(getattr(self, name), name)
        _count(self.tokens, "tokens")
        _seconds(self.seconds)
        self.checks = [c if isinstance(c, CheckResult) else CheckResult.from_dict(c) for c in self.checks]


# One attempt at one question: the final answer (if any), whether it was warned about, cost.
@dataclass
class TrialRecord(Record):
    run_id: str
    task_id: str
    trial: int
    delivered: bool
    answer: str | None = None
    warned: bool = False
    breaker_action: str | None = None
    error: str | None = None
    tokens: int = 0
    seconds: float = 0.0

    def __post_init__(self):
        _text(self.run_id, "run_id")
        _text(self.task_id, "task_id")
        _count(self.trial, "trial", 1)
        _require(type(self.delivered) is bool, "delivered must be true or false")
        _require(type(self.warned) is bool, "warned must be true or false")
        if self.delivered:
            _require(isinstance(self.answer, str), "a delivered trial needs an answer")
        else:
            _require(self.answer is None, "an undelivered trial must not have an answer")
        _require(self.breaker_action in (None,) + BREAKER_ACTIONS, f"breaker_action must be one of {BREAKER_ACTIONS}")
        _require(not (self.delivered and self.breaker_action in ("stop", "refuse")),
                 "a stopped or refused trial cannot be delivered")
        _count(self.tokens, "tokens")
        _seconds(self.seconds)


# The verdict on one trial from one grader.
@dataclass
class Grade(Record):
    run_id: str
    task_id: str
    trial: int
    grader: str
    result: str
    score: float | None = None
    detail: str = ""

    def __post_init__(self):
        _text(self.run_id, "run_id")
        _text(self.task_id, "task_id")
        _text(self.grader, "grader")
        _count(self.trial, "trial", 1)
        _require(self.result in RESULTS, f"result must be one of {RESULTS}")
        _require(self.score is None or 0 <= self.score <= 1, "score must be between 0 and 1")


# Add one record as a line to a JSONL file (one JSON object per line). Never edits old lines.
def append_jsonl(path, record: Record) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(record.to_dict(), ensure_ascii=False) + "\n")


# Read a JSONL file back into records, naming the line number if one is broken.
def read_jsonl(path, record_type: type) -> list:
    records = []
    with Path(path).open(encoding="utf-8") as handle:
        for number, line in enumerate(handle, 1):
            if not line.strip():
                continue
            try:
                records.append(record_type.from_dict(json.loads(line)))
            except (json.JSONDecodeError, RecordError) as exc:
                raise RecordError(f"{path}, line {number}: {exc}") from None
    return records
