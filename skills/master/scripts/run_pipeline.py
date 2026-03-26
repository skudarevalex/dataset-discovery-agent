"""
run_pipeline.py - master orchestrator: runs all 4 skills in sequence.

Pipeline:
  [1] search/run_all.py         -> data/raw_results.json
  [2] parse/parse_results.py    -> data/parsed.json
  [3] filter/filter_datasets.py -> data/datasets.json
  [4] monitor/monitor_diff.py   -> data/diff.json + data/previous_run.json
"""

import json
import logging
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

logging.basicConfig(
    level=logging.INFO,
    format="[master] %(levelname)s %(message)s",
    stream=sys.stdout,
)
log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Pipeline definition: (label, script_path, output_file)
# ---------------------------------------------------------------------------
STEPS = [
    (
        "search / run_all",
        ROOT / "skills" / "search"  / "scripts" / "run_all.py",
        ROOT / "data" / "raw_results.json",
    ),
    (
        "parse",
        ROOT / "skills" / "parse"   / "scripts" / "parse_results.py",
        ROOT / "data" / "parsed.json",
    ),
    (
        "filter",
        ROOT / "skills" / "filter"  / "scripts" / "filter_datasets.py",
        ROOT / "data" / "datasets.json",
    ),
    (
        "monitor",
        ROOT / "skills" / "monitor" / "scripts" / "monitor_diff.py",
        ROOT / "data" / "diff.json",
    ),
]


def count_records(path: Path) -> int | None:
    """Return len of JSON array in file, or None on error."""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, list):
            return len(data)
        if isinstance(data, dict):
            # diff.json is a dict — count total changes
            return (
                len(data.get("new_datasets", []))
                + len(data.get("removed_datasets", []))
                + len(data.get("changed_fields", []))
            )
        return None
    except Exception:
        return None


def run_step(label: str, script: Path, output: Path) -> bool:
    """Run one pipeline step. Returns True on success."""
    log.info("")
    log.info("=" * 55)
    log.info("[STEP] %s", label.upper())
    log.info("  script : %s", script.relative_to(ROOT))
    log.info("  output : %s", output.relative_to(ROOT))
    log.info("=" * 55)

    result = subprocess.run(
        [sys.executable, str(script)],
        cwd=str(ROOT),
        capture_output=False,   # stream stdout/stderr live
        text=True,
    )

    if result.returncode != 0:
        log.error("[STEP] %s FAILED (exit code %d)", label.upper(), result.returncode)
        return False

    if not output.exists():
        log.error("[STEP] %s FAILED — output file missing: %s", label.upper(), output)
        return False

    n = count_records(output)
    if n == 0 and label != "monitor":
        log.error("[STEP] %s FAILED — output file is empty", label.upper())
        return False

    log.info("[STEP] %s OK — %s records in %s",
             label.upper(), n if n is not None else "?", output.name)
    return True


def print_summary(results: list[tuple[str, bool, int | None]]) -> None:
    log.info("")
    log.info("=" * 55)
    log.info("PIPELINE SUMMARY")
    log.info("=" * 55)
    for label, ok, n in results:
        status = "OK  " if ok else "FAIL"
        count  = f"{n} records" if n is not None else "-"
        log.info("  [%s] %-28s %s", status, label, count)


def print_diff(diff_path: Path) -> None:
    if not diff_path.exists():
        return
    try:
        with open(diff_path, encoding="utf-8") as f:
            diff = json.load(f)
    except Exception:
        return

    log.info("")
    log.info("=" * 55)
    log.info("DIFF REPORT  (%s)", diff.get("run_date", "?"))
    log.info("=" * 55)
    log.info("  new:     %d", len(diff.get("new_datasets", [])))
    log.info("  removed: %d", len(diff.get("removed_datasets", [])))
    log.info("  changed: %d fields", len(diff.get("changed_fields", [])))

    for d in diff.get("new_datasets", []):
        log.info("  + [%s] %s", d.get("domain", "?"), d.get("name", "?"))
    for d in diff.get("removed_datasets", []):
        log.info("  - [%s] %s", d.get("domain", "?"), d.get("name", "?"))
    for c in diff.get("changed_fields", []):
        log.info("  ~ %s.%s: %s -> %s", c["id"], c["field"], c["old"], c["new"])


def run() -> bool:
    log.info("=" * 55)
    log.info("DATASET DISCOVERY PIPELINE START")
    log.info("=" * 55)

    step_results = []
    for label, script, output in STEPS:
        ok = run_step(label, script, output)
        n  = count_records(output) if output.exists() else None
        step_results.append((label, ok, n))
        if not ok:
            log.error("Pipeline aborted at step: %s", label)
            print_summary(step_results)
            return False

    print_summary(step_results)
    print_diff(ROOT / "data" / "diff.json")
    log.info("")
    log.info("PIPELINE COMPLETE")
    return True


if __name__ == "__main__":
    success = run()
    sys.exit(0 if success else 1)
