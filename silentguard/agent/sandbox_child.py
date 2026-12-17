"""Child process of sandbox.py: loads the table, runs the checked code, reports as JSON."""
import ast
import contextlib
import io
import json
import sys
import traceback

import numpy as np
import pandas as pd

# Tag that marks where our JSON result starts in the output. LIMIT cuts very long output.
MARKER = "@@RESULT@@"  # same as in sandbox.py
LIMIT = 4000


# Wrap pandas' to_datetime / to_numeric / to_timedelta so that each call counts how many
# values it turned into empty. This is the evidence behind the conversion-loss check.
def count_conversions(log: list) -> None:
    """Wrap pandas' converters to note how many values each call turned into nothing."""
    def wrap(name):
        original = getattr(pd, name)

        def converter(values, *args, **kwargs):
            result = original(values, *args, **kwargs)
            if isinstance(values, (pd.Series, pd.Index, np.ndarray, list)):
                present = pd.Series(values).notna().to_numpy()
                lost = int((present & pd.Series(result).isna().to_numpy()).sum())
                column = getattr(values, "name", None)
                log.append({"function": "pd." + name, "column": None if column is None else str(column),
                            "values": int(present.sum()), "lost": lost})
            return result

        setattr(pd, name, converter)

    for name in ("to_datetime", "to_numeric", "to_timedelta"):
        wrap(name)


# Read code from stdin, load the table as df, run the code, print one JSON result.
def main() -> None:
    code = sys.stdin.read()
    try:
        df = pd.read_csv(sys.argv[1])
    except UnicodeDecodeError:
        df = pd.read_csv(sys.argv[1], encoding="latin-1")
    report = {"ok": True, "error": None, "rows_before": len(df), "columns_before": len(df.columns)}
    report["conversions"] = []
    count_conversions(report["conversions"])
    scope = {"df": df, "pd": pd, "np": np}
    printed = io.StringIO()
    try:
        # Like a notebook: if the last line is just a value, print it.
        tree = ast.parse(code)
        # As in a notebook, show the value of a final bare expression.
        last = tree.body.pop() if tree.body and isinstance(tree.body[-1], ast.Expr) else None
        with contextlib.redirect_stdout(printed):
            exec(compile(tree, "<code>", "exec"), scope)
            if last is not None:
                value = eval(compile(ast.Expression(last.value), "<code>", "eval"), scope)
                if value is not None:
                    print(value)
    # Any error in the model's code is reported, not raised.
    except BaseException as exc:
        report["ok"] = False
        report["error"] = "".join(traceback.format_exception_only(type(exc), exc)).strip()[:1000]
    # Record the table size after the code ran (to see rows or columns lost).
    after = scope.get("df")
    if isinstance(after, pd.DataFrame):
        report["rows_after"], report["columns_after"] = len(after), len(after.columns)
    output = printed.getvalue()
    report["output"] = output if len(output) <= LIMIT else output[:LIMIT] + "\n... (output cut)"
    sys.stdout.write(MARKER + json.dumps(report))


if __name__ == "__main__":
    main()
