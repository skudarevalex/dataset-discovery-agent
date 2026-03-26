"""
monitor_diff.py - diff current vs previous run, update previous_run.json.

Reads:  data/datasets.json + data/previous_run.json
Writes: data/diff.json
        data/previous_run.json  (overwritten with current state)
"""

import json
import logging
import shutil
import sys
from datetime import date
from pathlib import Path

ROOT          = Path(__file__).resolve().parents[3]
DATASETS_PATH = ROOT / "data" / "datasets.json"
PREV_PATH     = ROOT / "data" / "previous_run.json"
DIFF_PATH     = ROOT / "data" / "diff.json"

# Fields to track for changes (exclude volatile / non-meaningful ones)
TRACKED_FIELDS = {"wsi_count", "license", "access", "last_updated"}

logging.basicConfig(
    level=logging.INFO,
    format="[monitor] %(levelname)s %(message)s",
    stream=sys.stdout,
)
log = logging.getLogger(__name__)


def load_json(path: Path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def index_by_id(records: list) -> dict:
    return {r["id"]: r for r in records if r.get("id")}


def compute_diff(current: list, previous: list) -> dict:
    cur_idx  = index_by_id(current)
    prev_idx = index_by_id(previous)

    new_datasets     = [r for rid, r in cur_idx.items()  if rid not in prev_idx]
    removed_datasets = [r for rid, r in prev_idx.items() if rid not in cur_idx]

    changed_fields = []
    for rid in cur_idx:
        if rid not in prev_idx:
            continue
        cur_rec  = cur_idx[rid]
        prev_rec = prev_idx[rid]
        for field in TRACKED_FIELDS:
            cur_val  = cur_rec.get(field)
            prev_val = prev_rec.get(field)
            if cur_val != prev_val:
                changed_fields.append({
                    "id":    rid,
                    "field": field,
                    "old":   prev_val,
                    "new":   cur_val,
                })

    return {
        "run_date":        str(date.today()),
        "new_datasets":    new_datasets,
        "removed_datasets": removed_datasets,
        "changed_fields":  changed_fields,
    }


def run() -> dict:
    log.info("=== monitor START ===")

    current = load_json(DATASETS_PATH)
    log.info("Current datasets: %d", len(current))

    raw_prev = load_json(PREV_PATH)
    # previous_run.json can be {} (first run) or [] or a list
    if isinstance(raw_prev, dict) and not raw_prev:
        log.info("previous_run.json is empty — first run, all datasets are new.")
        previous = []
    elif isinstance(raw_prev, list):
        previous = raw_prev
    else:
        log.warning("Unexpected format in previous_run.json, treating as empty.")
        previous = []

    log.info("Previous datasets: %d", len(previous))

    diff = compute_diff(current, previous)

    log.info("--- Diff summary ---")
    log.info("  new:     %d", len(diff["new_datasets"]))
    log.info("  removed: %d", len(diff["removed_datasets"]))
    log.info("  changed: %d fields", len(diff["changed_fields"]))

    if diff["new_datasets"]:
        log.info("  New datasets:")
        for d in diff["new_datasets"]:
            log.info("    + [%s] %s", d.get("domain", "?"), d.get("name", "?"))

    if diff["removed_datasets"]:
        log.info("  Removed datasets:")
        for d in diff["removed_datasets"]:
            log.info("    - [%s] %s", d.get("domain", "?"), d.get("name", "?"))

    if diff["changed_fields"]:
        log.info("  Changed fields:")
        for c in diff["changed_fields"]:
            log.info("    ~ %s.%s: %s -> %s", c["id"], c["field"], c["old"], c["new"])

    # Write diff.json
    with open(DIFF_PATH, "w", encoding="utf-8") as f:
        json.dump(diff, f, ensure_ascii=False, indent=2)
    log.info("Written -> %s", DIFF_PATH)

    # Overwrite previous_run.json with current state (LAST step)
    shutil.copy2(DATASETS_PATH, PREV_PATH)
    log.info("Updated previous_run.json <- datasets.json")

    log.info("=== monitor DONE ===")
    return diff


if __name__ == "__main__":
    run()
