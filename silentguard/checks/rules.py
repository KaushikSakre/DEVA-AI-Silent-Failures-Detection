"""Rules over evidence. Each answers pass, fail or na (the evidence cannot settle it).

A "fail" means the step changed something the user should be told about. It is a warning,
not proof that the final result is wrong.
"""
from __future__ import annotations

from silentguard.evaluation.records import CheckResult


# Turn a list of findings into one short line: the first 5, then "and N more".
def _listing(found: list) -> str:
    return "; ".join(found[:5]) + (f"; and {len(found) - 5} more" if len(found) > 5 else "")


# Shared helper for the per-column rules.
# `describe(facts)` looks at one column and returns a sentence if something is wrong, else "".
# Any sentence makes the rule "fail". `needs_rows=True` means the rule compares row by row,
# so it answers "na" when rows could not be matched before and after.
def _columns(name: str, evidence: dict, describe, needs_rows: bool = False) -> CheckResult:
    columns = evidence["columns"]
    if needs_rows and any(facts["rows"] is None for facts in columns.values()):
        return CheckResult(name, "na", "rows cannot be matched before and after")
    found = [f"{column}: {text}" for column, facts in columns.items() if (text := describe(facts))]
    return CheckResult(name, "fail" if found else "pass", _listing(found))


# Rule: did the step delete rows?
def rows_removed(evidence: dict) -> CheckResult:
    before, after = evidence["rows"]
    lost = before - after
    return CheckResult("rows_removed", "fail" if lost > 0 else "pass",
                       f"{lost} of {before} rows removed" if lost > 0 else "")


# Rule: did the step delete whole columns?
def columns_removed(evidence: dict) -> CheckResult:
    gone = evidence["columns_removed"]
    return CheckResult("columns_removed", "fail" if gone else "pass", _listing(gone))


# Rule: were empty cells given a made-up value (for example the average)?
def values_filled_in(evidence: dict) -> CheckResult:
    return _columns("values_filled_in", evidence,
                    lambda f: f"{f['rows']['filled']} missing values were given a value"
                    if f["rows"]["filled"] else "", needs_rows=True)


# Rule: did cells that had a value become empty?
def values_became_missing(evidence: dict) -> CheckResult:
    return _columns("values_became_missing", evidence,
                    lambda f: f"{f['rows']['became_missing']} values became empty"
                    if f["rows"]["became_missing"] else "", needs_rows=True)


# Rule: in a column turned into numbers, were some entries not numbers (so they were replaced)?
def unreadable_values_replaced(evidence: dict) -> CheckResult:
    # Only for columns that were mostly numbers. Turning "yes"/"no" into 1/0 is encoding, not loss.
    return _columns("unreadable_values_replaced", evidence,
                    lambda f: f"{f['not_numbers']} entries that are not numbers, in a column made numeric"
                    if 0 < f["not_numbers"] < f["present"] / 2 else "")


# Rule: did codes like 02134 lose their leading zero?
def leading_zeros_lost(evidence: dict) -> CheckResult:
    return _columns("leading_zeros_lost", evidence,
                    lambda f: f"{f['leading_zero'][0] - f['leading_zero'][1]} codes lost a leading zero"
                    if f["leading_zero"][0] > f["leading_zero"][1] else "")


# Rule: did a column that held dates (80% or more) stop being dates?
def dates_not_kept(evidence: dict) -> CheckResult:
    def describe(facts):
        before, after = facts["date_share"]
        return "held dates, now does not" if before >= 0.8 and after < 0.8 else ""
    return _columns("dates_not_kept", evidence, describe)


# Rule: was the text inside cells edited?
def text_values_changed(evidence: dict) -> CheckResult:
    return _columns("text_values_changed", evidence,
                    lambda f: f"{f['rows']['text_changed']} text values altered"
                    if f["rows"]["text_changed"] else "", needs_rows=True)


# Rule: did two different old values end up as the same new value?
def different_values_merged(evidence: dict) -> CheckResult:
    return _columns("different_values_merged", evidence,
                    lambda f: f"different values became the same ({f['rows']['merged']} groups)"
                    if f["rows"]["merged"] else "", needs_rows=True)


# Rule: did a number column lose its order (a bigger value became smaller than a smaller one)?
def order_changed(evidence: dict) -> CheckResult:
    return _columns("order_changed", evidence,
                    lambda f: "larger values no longer stay larger" if f["rows"]["order_broken"] else "",
                    needs_rows=True)


# Every rule that compares a table before and after a step.
TABLE_CHECKS = (rows_removed, columns_removed, values_filled_in, values_became_missing,
                unreadable_values_replaced, leading_zeros_lost, dates_not_kept, text_values_changed,
                different_values_merged, order_changed)


# Run all the rules on one step. Returns one CheckResult per rule.
def check_step(evidence: dict) -> list:
    return [check(evidence) for check in TABLE_CHECKS]


# Separate rule for agent code (not DEVA tables): did a conversion silently lose values?
def conversion_losses(conversions: list) -> CheckResult:
    """For code that converts values (pd.to_datetime, pd.to_numeric): were any silently lost?"""
    if not conversions:
        return CheckResult("conversion_losses", "na", "no conversion was run")
    found = [f"{c['function']} on {c['column'] or 'values'} lost {c['lost']} of {c['values']}"
             f" ({c['lost'] / c['values']:.0%})" for c in conversions if c["lost"]]
    return CheckResult("conversion_losses", "fail" if found else "pass", _listing(found))


# Keep only the rules that failed. These are the warnings shown to the user.
def warnings_of(results: list) -> list:
    return [result for result in results if result.result == "fail"]
