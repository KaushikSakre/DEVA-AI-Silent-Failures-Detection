"""Child process of sandbox.py: loads the table, runs the checked code, reports as JSON."""
import ast
import contextlib
import io
import json
import sys
import traceback

import numpy as np
import pandas as pd

MARKER = "@@RESULT@@"  # same as in sandbox.py
LIMIT = 4000


def main() -> None:
    code = sys.stdin.read()
    try:
        df = pd.read_csv(sys.argv[1])
    except UnicodeDecodeError:
        df = pd.read_csv(sys.argv[1], encoding="latin-1")
    report = {"ok": True, "error": None, "rows_before": len(df), "columns_before": len(df.columns)}
    scope = {"df": df, "pd": pd, "np": np}
    printed = io.StringIO()
    try:
        tree = ast.parse(code)
        # As in a notebook, show the value of a final bare expression.
        last = tree.body.pop() if tree.body and isinstance(tree.body[-1], ast.Expr) else None
        with contextlib.redirect_stdout(printed):
            exec(compile(tree, "<code>", "exec"), scope)
            if last is not None:
                value = eval(compile(ast.Expression(last.value), "<code>", "eval"), scope)
                if value is not None:
                    print(value)
    except BaseException as exc:
        report["ok"] = False
        report["error"] = "".join(traceback.format_exception_only(type(exc), exc)).strip()[:1000]
    after = scope.get("df")
    if isinstance(after, pd.DataFrame):
        report["rows_after"], report["columns_after"] = len(after), len(after.columns)
    output = printed.getvalue()
    report["output"] = output if len(output) <= LIMIT else output[:LIMIT] + "\n... (output cut)"
    sys.stdout.write(MARKER + json.dumps(report))


if __name__ == "__main__":
    main()
