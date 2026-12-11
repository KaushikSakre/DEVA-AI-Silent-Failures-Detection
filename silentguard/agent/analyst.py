"""The plain agent (configuration A0): a model that may run Python, with no checks or breaker."""
from __future__ import annotations

import hashlib
import json
import re
import time
from pathlib import Path

import pandas as pd

from silentguard.agent.llm import BadReply
from silentguard.agent.sandbox import run_code
from silentguard.checks.rules import conversion_losses
from silentguard.evaluation.records import StepRecord, Task, TrialRecord

PROMPT_VERSION = "a0-v1"
ANSWER = re.compile(r"@\w+\[.*?\]")

SYSTEM = """You are a data analyst. Answer the question about one table.
Use the run_python tool to compute. The table is already loaded as the pandas DataFrame `df`;
`pd` and `np` are available. Each call starts again from the original table, so include every
step you need. Print what you want to see. You cannot read or write files or use the network.
Never guess a number: compute it.
When you are done, reply without calling a tool, giving every requested value exactly in the
required answer format, for example @mean_value[12.34]."""

TOOLS = [{"type": "function", "function": {
    "name": "run_python",
    "description": "Run Python on the DataFrame df and return what it prints.",
    "parameters": {"type": "object", "properties": {"code": {"type": "string"}}, "required": ["code"]},
}}]


def describe(table: str) -> str:
    try:
        head = pd.read_csv(table, nrows=3)
    except UnicodeDecodeError:
        head = pd.read_csv(table, nrows=3, encoding="latin-1")
    columns = ", ".join(f"{name} ({kind})" for name, kind in head.dtypes.items())
    return f"Columns: {columns}\nFirst rows:\n{head.to_string(index=False, max_colwidth=30)}"[:3000]


def _arguments(call: dict) -> str:
    try:
        return str(json.loads(call["function"]["arguments"])["code"])
    except (KeyError, TypeError, ValueError):
        return ""


def solve(task: Task, client, run_id: str, trial: int = 1, max_steps: int = 8) -> tuple:
    """Return (TrialRecord, [StepRecord]). Provider failures (LLMError) are not caught."""
    table = task.files[0]
    table_hash = hashlib.sha256(Path(table).read_bytes()).hexdigest()
    messages = [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": f"{task.question}\n\nAnswer format: {task.answer_format}\n\n"
                                    f"{describe(table)}"},
    ]
    steps, tokens, answer, error, reminded = [], 0, None, "step limit reached without an answer", False
    started = time.perf_counter()

    for _ in range(max_steps):
        try:
            reply, used = client.chat(messages, TOOLS)
        except BadReply as exc:
            error = f"unusable reply from the model: {exc}"[:500]
            messages.append({"role": "user", "content": "That tool call was malformed. Call run_python "
                                                        "with a single string argument named code."})
            continue
        tokens += used
        calls = reply.get("tool_calls") or []
        content = (reply.get("content") or "").strip()

        if calls:
            messages.append({"role": "assistant", "content": content, "tool_calls": calls})
            for number, call in enumerate(calls):
                code = _arguments(call)
                began = time.perf_counter()
                done = run_code(code, table)
                steps.append(StepRecord(
                    run_id=run_id, task_id=task.task_id, trial=trial, step=len(steps) + 1,
                    operator="python", ok=done["ok"],
                    arguments={"code": code, "output": done["output"]}, input_hashes=[table_hash],
                    rows_before=done["rows_before"], rows_after=done["rows_after"],
                    columns_before=done["columns_before"], columns_after=done["columns_after"],
                    checks=[conversion_losses(done["conversions"])],
                    error=done["error"], tokens=used if number == 0 else 0,
                    seconds=round(time.perf_counter() - began, 3)))
                shown = done["output"] if done["ok"] else f"{done['output']}\nERROR: {done['error']}"
                messages.append({"role": "tool", "tool_call_id": call["id"],
                                 "content": shown.strip() or "(nothing was printed)"})
            continue

        if ANSWER.search(content) or (reminded and content):
            answer, error = content, None
            break
        reminded = True
        messages.append({"role": "assistant", "content": content})
        messages.append({"role": "user", "content": f"Give the final answer in this format: {task.answer_format}"})

    record = TrialRecord(run_id=run_id, task_id=task.task_id, trial=trial, delivered=answer is not None,
                         answer=answer, error=error, tokens=tokens,
                         seconds=round(time.perf_counter() - started, 3))
    return record, steps
