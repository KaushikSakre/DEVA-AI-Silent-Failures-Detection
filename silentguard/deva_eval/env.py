"""Record the environment and check that DEVA's original files are unchanged.

    python -m silentguard.deva_eval.env

Writes experiments/deva/env.json: Python and package versions, our git commit, the hash check of the
original deva_ai/ files against experiments/baseline/deva_original_manifest.json, and the manifest hash.
No keys or secrets are read.
"""
from __future__ import annotations

import hashlib
import json
import platform
import subprocess
from datetime import datetime, timezone
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASELINE = ROOT / "experiments" / "baseline" / "deva_original_manifest.json"
MANIFEST = ROOT / "experiments" / "deva" / "manifest.csv"
OUT = ROOT / "experiments" / "deva" / "env.json"
PACKAGES = ("pandas", "numpy", "scikit-learn", "scipy", "openpyxl", "pydantic", "crewai", "streamlit")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def version(name: str) -> str:
    try:
        return metadata.version(name)
    except metadata.PackageNotFoundError:
        return "not installed"


def check_deva_files() -> dict:
    """Compare every file in the baseline manifest with the file on disk."""
    expected = json.loads(BASELINE.read_text(encoding="utf-8"))["files"]
    changed, missing = [], []
    for name, digest in expected.items():
        path = ROOT / name
        if not path.exists():
            missing.append(name)
        elif sha256(path) != digest:
            changed.append(name)
    return {"checked": len(expected), "changed": changed, "missing": missing}


def git(*args: str) -> str:
    try:
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        return "unknown"


def main() -> None:
    record = {
        "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "python": platform.python_version(),
        "os": platform.platform(),
        "packages": {name: version(name) for name in PACKAGES},
        "deva_requires_python": ">=3.10,<3.13 (deva_ai/pyproject.toml); the tool-level runs use Python "
                                f"{platform.python_version()} and call the tools directly, without crewai",
        "git_commit": git("rev-parse", "HEAD"),
        "git_dirty_files": [line for line in git("status", "--short").splitlines() if line],
        "deva_original_files": check_deva_files(),
        "manifest_sha256": sha256(MANIFEST) if MANIFEST.exists() else None,
        "thresholds_sha256": None,      # filled in when thresholds.yaml exists (frozen on Day 10)
        "llm": "none used at tool level (Level B model and provider still open)",
    }
    OUT.write_text(json.dumps(record, indent=1), encoding="utf-8")
    print(json.dumps(record, indent=1))


if __name__ == "__main__":
    main()
