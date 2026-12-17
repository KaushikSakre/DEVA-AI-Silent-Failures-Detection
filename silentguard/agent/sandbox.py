"""Runs model-written Python on one table, with limits.

The code is checked before it runs (allowed imports only; no file, network or system access),
then runs in a separate process with a time limit and without our environment variables.
This is a guard against mistakes and simple misuse, NOT a security sandbox. Do not use it on
untrusted users or untrusted data.
"""
from __future__ import annotations

import ast
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

# The helper script that actually runs the code, and the marker that tags its result.
CHILD = Path(__file__).resolve().with_name("sandbox_child.py")
MARKER = "@@RESULT@@"

# Allow-list of libraries, and block-lists of names the code may not use (files, system, network).
ALLOWED_IMPORTS = {"pandas", "numpy", "scipy", "sklearn", "math", "statistics", "re", "datetime",
                   "collections", "itertools"}
BANNED_NAMES = {"open", "eval", "exec", "compile", "__import__", "globals", "locals", "vars", "getattr",
                "setattr", "delattr", "input", "breakpoint", "help", "exit", "quit", "memoryview"}
BANNED_ATTRIBUTES = {"os", "sys", "io", "subprocess", "builtins", "ctypes", "ctypeslib", "pickle",
                     "system", "popen", "common", "compat", "core", "testing", "f2py", "distutils",
                     "datasets", "eval", "exec", "open", "load", "save", "savez", "savetxt", "loadtxt",
                     "genfromtxt", "fromfile", "tofile", "memmap", "ExcelWriter", "ExcelFile", "HDFStore"}
# Pandas methods starting with to_ that are harmless (the rest, such as to_csv, could write files).
SAFE_TO = {"to_numeric", "to_datetime", "to_timedelta", "to_list", "to_dict", "to_numpy", "to_frame",
           "to_period", "to_timestamp", "to_string", "to_pydatetime", "to_records", "to_flat_index"}


# The code asked for something it may not do.
class Blocked(ValueError):
    """The code asked for something it may not do."""


# Is this attribute or function name allowed?
def _name_allowed(name: str) -> bool:
    if name.startswith("__") or name in BANNED_ATTRIBUTES:
        return False
    if name.startswith(("read_", "fetch_", "load_")):
        return False
    return not name.startswith("to_") or name in SAFE_TO


# Read the code (without running it) and refuse anything outside the allow-list.
def check_code(code: str) -> None:
    try:
        tree = ast.parse(code)
    except SyntaxError as exc:
        raise Blocked(f"syntax error: {exc.msg} (line {exc.lineno})") from None
    for node in ast.walk(tree):
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            module = getattr(node, "module", None)
            paths = [module] if module else [alias.name for alias in node.names]
            for path in paths:
                parts = (path or "").split(".")
                if parts[0] not in ALLOWED_IMPORTS or not all(map(_name_allowed, parts[1:])):
                    raise Blocked(f"import not allowed: {path}")
            if isinstance(node, ast.ImportFrom):
                if node.level or any(a.name == "*" or not _name_allowed(a.name) for a in node.names):
                    raise Blocked(f"import not allowed from {module}")
        elif isinstance(node, ast.Name) and (node.id in BANNED_NAMES or node.id.startswith("__")):
            raise Blocked(f"name not allowed: {node.id}")
        elif isinstance(node, ast.Attribute) and not _name_allowed(node.attr):
            raise Blocked(f"attribute not allowed: {node.attr} (the table is already loaded as df; "
                          "print results instead of saving them)")
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) and "__" in node.value:
            raise Blocked("strings containing double underscores are not allowed")


# Run the checked code in a separate process with a time limit, and return what it printed,
# any error, table sizes before/after, and the conversion-loss counts.
def run_code(code: str, table: str, timeout: float = 60.0) -> dict:
    """Run code with the table loaded as `df`. Never raises for a failure of the code itself."""
    result = {"ok": False, "output": "", "error": None, "rows_before": None, "columns_before": None,
              "rows_after": None, "columns_after": None, "conversions": []}
    try:
        check_code(code)
    except Blocked as exc:
        return {**result, "error": f"blocked: {exc}"}
    # Pass on only a few harmless environment variables (so the API key is never visible to the code).
    keep = {k: v for k, v in os.environ.items() if k.upper() in ("SYSTEMROOT", "TEMP", "TMP", "PATH", "APPDATA")}
    with tempfile.TemporaryDirectory() as folder:
        try:
            done = subprocess.run(
                [sys.executable, "-E", "-P", "-X", "utf8", str(CHILD), str(Path(table).resolve())],
                input=code, capture_output=True, text=True, encoding="utf-8", errors="replace",
                timeout=timeout, cwd=folder, env=keep)
        except subprocess.TimeoutExpired:
            return {**result, "error": f"timed out after {timeout:.0f} s"}
    # The result is the JSON after the marker. No marker means the process crashed.
    _, found, payload = done.stdout.rpartition(MARKER)
    if not found:
        return {**result, "error": f"the code process crashed: {done.stderr[-500:]}"}
    return {**result, **json.loads(payload)}
