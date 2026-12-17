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

# Bump this when SYSTEM changes, so old and new runs are never mixed up.
PROMPT_VERSION = "a0-v1"
# Matches the required answer format, for example @mean_value[12.34].
ANSWER = re.compile(r"@\w+\[.*?\]")

# The instructions the model always receives.
SYSTEM = """You are a data analyst. Answer the question about one table.
Use the run_python tool to compute. The table is already loaded as the pandas DataFrame `df`;
`pd` and `np` are available. Each call starts again from the original table, so include every
step you need. Print what you want to see. You cannot read or write files or use the network.
Never guess a number: compute it.
When you are done, reply without calling a tool, giving every requested value exactly in the
required answer format, for example @mean_value[12.34]."""

# The one tool the model may call: run Python on the table.
TOOLS = [{"type": "function", "function": {
    "name": "run_python",
    "description": "Run Python on the DataFrame df and return what it prints.",
    "parameters": {"type": "object", "properties": {"code": {"type": "string"}}, "required": ["code"]},
}}]


# Short preview of the table (column types and first 3 rows) given to the model.
def describe(table: str) -> str:
    try:
        head = pd.read_csv(table, nrows=3)
    except UnicodeDecodeError:
        head = pd.read_csv(table, nrows=3, encoding="latin-1")
    columns = ", ".join(f"{name} ({kind})" for name, kind in head.dtypes.items())
    return f"Columns: {columns}\nFirst rows:\n{head.to_string(index=False, max_colwidth=30)}"[:3000]


# Pull the Python code out of a tool call; empty string if the call is malformed.
def _arguments(call: dict) -> str:
    try:
        return str(json.loads(call["function"]["arguments"])["code"])
    except (KeyError, TypeError, ValueError):
        return ""


# Answer one question. Loop: ask the model, run any code it asks for, feed the output back,
# and stop when it gives a final answer or reaches max_steps.
def solve(task: Task, client, run_id: str, trial: int = 1, max_steps: int = 8) -> tuple:
    """Return (TrialRecord, [StepRecord]). Provider failures (LLMError) are not caught."""
    table = task.files[0]
    table_hash = hashlib.sha256(Path(table).read_bytes()).hexdigest()
    messages = [
        {"role": "system", "content": SYSTEM},
        {"role": "user", "content": f"{task.question}\n\nAnswer format: {task.answer_format}\n\n"
                                    f"{describe(table)}"},
    ]
    # State for this question: step records, tokens used, final answer, error message.
    steps, tokens, answer, error, reminded = [], 0, None, "step limit reached without an answer", False
    started = time.perf_counter()

    # One round of conversation with the model per loop.
    for _ in range(max_steps):
        try:
            reply, used = client.chat(messages, TOOLS)
        # The model's reply was unusable: remember why, tell it, and try again.
        except BadReply as exc:
            error = f"unusable reply from the model: {exc}"[:500]
            messages.append({"role": "user", "content": "That tool call was malformed. Call run_python "
                                                        "with a single string argument named code."})
            continue
        tokens += used
        calls = reply.get("tool_calls") or []
        content = (reply.get("content") or "").strip()

        # The model asked to run code.
        if calls:
            messages.append({"role": "assistant", "content": content, "tool_calls": calls})
            for number, call in enumerate(calls):
                code = _arguments(call)
                began = time.perf_counter()
                # Run the code in a separate guarded process.
                done = run_code(code, table)
                # Save what the step did, including the conversion check (lost values?).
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
                # Give the printed output (or the error) back to the model.
                messages.append({"role": "tool", "tool_call_id": call["id"],
                                 "content": shown.strip() or "(nothing was printed)"})
            continue

        # No code requested: accept the reply as the final answer if it has the right format
        # (or if we already reminded it once).
        if ANSWER.search(content) or (reminded and content):
            answer, error = content, None
            break
        reminded = True
        messages.append({"role": "assistant", "content": content})
        messages.append({"role": "user", "content": f"Give the final answer in this format: {task.answer_format}"})

    # Save the outcome of this question.
    record = TrialRecord(run_id=run_id, task_id=task.task_id, trial=trial, delivered=answer is not None,
                         answer=answer, error=error, tokens=tokens,
                         seconds=round(time.perf_counter() - started, 3))
    return record, steps
