"""Rules over evidence. Each answers pass, fail or na (the evidence cannot settle it).

A "fail" means the step changed something the user should be told about. It is a warning,
not proof that the final result is wrong.
"""
from __future__ import annotations

from silentguard.evaluation.records import CheckResult


def _listing(found: list) -> str:
    return "; ".join(found[:5]) + (f"; and {len(found) - 5} more" if len(found) > 5 else "")


def _columns(name: str, evidence: dict, describe, needs_rows: bool = False) -> CheckResult:
    columns = evidence["columns"]
    if needs_rows and any(facts["rows"] is None for facts in columns.values()):
        return CheckResult(name, "na", "rows cannot be matched before and after")
    found = [f"{column}: {text}" for column, facts in columns.items() if (text := describe(facts))]
    return CheckResult(name, "fail" if found else "pass", _listing(found))


def rows_removed(evidence: dict) -> CheckResult:
    before, after = evidence["rows"]
    lost = before - after
    return CheckResult("rows_removed", "fail" if lost > 0 else "pass",
                       f"{lost} of {before} rows removed" if lost > 0 else "")


def columns_removed(evidence: dict) -> CheckResult:
    gone = evidence["columns_removed"]
    return CheckResult("columns_removed", "fail" if gone else "pass", _listing(gone))


def values_filled_in(evidence: dict) -> CheckResult:
    return _columns("values_filled_in", evidence,
                    lambda f: f"{f['rows']['filled']} missing values were given a value"
                    if f["rows"]["filled"] else "", needs_rows=True)


def values_became_missing(evidence: dict) -> CheckResult:
    return _columns("values_became_missing", evidence,
                    lambda f: f"{f['rows']['became_missing']} values became empty"
                    if f["rows"]["became_missing"] else "", needs_rows=True)


def unreadable_values_replaced(evidence: dict) -> CheckResult:
    # Only for columns that were mostly numbers. Turning "yes"/"no" into 1/0 is encoding, not loss.
    return _columns("unreadable_values_replaced", evidence,
                    lambda f: f"{f['not_numbers']} entries that are not numbers, in a column made numeric"
                    if 0 < f["not_numbers"] < f["present"] / 2 else "")


def leading_zeros_lost(evidence: dict) -> CheckResult:
    return _columns("leading_zeros_lost", evidence,
                    lambda f: f"{f['leading_zero'][0] - f['leading_zero'][1]} codes lost a leading zero"
                    if f["leading_zero"][0] > f["leading_zero"][1] else "")


def dates_not_kept(evidence: dict) -> CheckResult:
    def describe(facts):
        before, after = facts["date_share"]
        return "held dates, now does not" if before >= 0.8 and after < 0.8 else ""
    return _columns("dates_not_kept", evidence, describe)


def text_values_changed(evidence: dict) -> CheckResult:
    return _columns("text_values_changed", evidence,
                    lambda f: f"{f['rows']['text_changed']} text values altered"
                    if f["rows"]["text_changed"] else "", needs_rows=True)


def different_values_merged(evidence: dict) -> CheckResult:
    return _columns("different_values_merged", evidence,
                    lambda f: f"different values became the same ({f['rows']['merged']} groups)"
                    if f["rows"]["merged"] else "", needs_rows=True)


def order_changed(evidence: dict) -> CheckResult:
    return _columns("order_changed", evidence,
                    lambda f: "larger values no longer stay larger" if f["rows"]["order_broken"] else "",
                    needs_rows=True)


TABLE_CHECKS = (rows_removed, columns_removed, values_filled_in, values_became_missing,
                unreadable_values_replaced, leading_zeros_lost, dates_not_kept, text_values_changed,
                different_values_merged, order_changed)


def check_step(evidence: dict) -> list:
    return [check(evidence) for check in TABLE_CHECKS]


def conversion_losses(conversions: list) -> CheckResult:
    """For code that converts values (pd.to_datetime, pd.to_numeric): were any silently lost?"""
    if not conversions:
        return CheckResult("conversion_losses", "na", "no conversion was run")
    found = [f"{c['function']} on {c['column'] or 'values'} lost {c['lost']} of {c['values']}"
             f" ({c['lost'] / c['values']:.0%})" for c in conversions if c["lost"]]
    return CheckResult("conversion_losses", "fail" if found else "pass", _listing(found))


def warnings_of(results: list) -> list:
    return [result for result in results if result.result == "fail"]
