"""Circuit breaker: stop DEVA's tool at the first step the detector calls serious.

    python -m silentguard.deva_eval.breaker     (breaker on, validation tables only)

The breaker plugs into the tracer's step hook and raises `Halt` between two steps. DEVA's own `_run`
catches it and returns an error before it saves any file. Nothing in deva_ai/ changes. It sees only
the table before and after a step, never fault labels or the oracle.

A trust floor is used only if thresholds.yaml has a `trust_floor` line. None is set: choosing it
needs an audited answer key.
"""
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from silentguard.deva_eval.detector import detect_step, load_thresholds
from silentguard.deva_eval.harness import MANIFEST, ROOT, RUNS, run_table

REPORT = ROOT / "experiments" / "deva" / "reports" / "breaker_v1_validation.csv"


class Halt(Exception):
    """Raised to stop DEVA between two steps."""


class Breaker:
    """One per table: collects the flags and remembers why it halted."""

    def __init__(self, thresholds: dict | None = None):
        self.thresholds = load_thresholds() if thresholds is None else thresholds
        self.flags, self.halted = [], None

    def watch(self, trace) -> None:
        trace.on_step = lambda *step: self.check(trace.trust, *step)

    def check(self, trust: float, tool: str, step: int, name: str, before, after) -> None:
        new = detect_step(tool, step, name, before, after, self.thresholds)
        self.flags += new
        serious = [f for f in new if f["severity"] == "serious"]
        floor = self.thresholds.get("trust_floor")
        if serious:
            serious[0]["halt"] = True
            reason = ", ".join(f["rule"] for f in serious)
        elif floor is not None and trust < floor:
            reason = "trust_floor"
        else:
            return
        self.halted = {"tool": tool, "step": step, "name": name, "reason": reason}
        raise Halt(f"circuit breaker: {reason} at step {step} ({name})")


def compare(rows: list) -> pd.DataFrame:
    """Breaker off (oracle verdict on the saved run) against breaker on (halted or not).

    Natural and injected tables are never pooled. `clean` means the oracle found no harm with the
    breaker off, so a halt there is a false halt."""
    out = []
    for kind in ("natural", "injected"):
        group = [r for r in rows if r["set"] == kind]
        silent = [r for r in group if r["off_silent"]]
        harmed = [r for r in group if r["off_harmful"]]
        clean = [r for r in group if not r["off_harmful"]]
        out.append({"set": kind, "runs": len(group), "halted": sum(r["halted"] for r in group),
                    "silent_off": len(silent), "silent_halted": sum(r["halted"] for r in silent),
                    "harmed_off": len(harmed), "harmed_halted": sum(r["halted"] for r in harmed),
                    "clean_off": len(clean), "false_halts": sum(r["halted"] for r in clean)})
    return pd.DataFrame(out)


def main() -> None:
    manifest = pd.read_csv(MANIFEST)
    rows = []
    for table in manifest[manifest["split"] == "validation"].itertuples():   # held-out is never opened here
        off = json.loads((RUNS / f"{table.table_id}-off" / "oracle.json").read_text(encoding="utf-8"))
        breaker = Breaker()
        record = run_table(table.table_id, ROOT / table.local_path, f"{table.table_id}-on",
                           mode="breaker_on", breaker=breaker)
        rows.append({"set": "injected" if table.table_id.startswith("inj-") else "natural",
                     "off_silent": bool(off["silent_failure"]), "off_harmful": off["harmful_count"] > 0,
                     "halted": breaker.halted is not None})
        print(table.table_id, record["status"], breaker.halted["reason"] if breaker.halted else "", flush=True)
    result = compare(rows)
    REPORT.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(REPORT, index=False)
    print(result.to_string(index=False))


if __name__ == "__main__":
    main()
