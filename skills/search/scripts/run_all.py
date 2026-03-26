"""
run_all.py - merge all per-source raw result files into data/raw_results.json.

Reads:  data/raw_results_<source>.json  (one per source)
Writes: data/raw_results.json           (merged)
"""

import json
import logging
import sys
from pathlib import Path

ROOT        = Path(__file__).resolve().parents[3]
DATA_DIR    = ROOT / "data"
OUTPUT_PATH = DATA_DIR / "raw_results.json"

logging.basicConfig(
    level=logging.INFO,
    format="[run_all] %(levelname)s %(message)s",
    stream=sys.stdout,
)
log = logging.getLogger(__name__)


def run():
    log.info("=== run_all START ===")
    source_files = sorted(DATA_DIR.glob("raw_results_*.json"))
    if not source_files:
        log.warning("No raw_results_*.json files found in %s", DATA_DIR)
        return []

    merged = []
    for path in source_files:
        with open(path, encoding="utf-8") as f:
            records = json.load(f)
        log.info("  %s: %d records", path.name, len(records))
        merged.extend(records)

    log.info("Total merged: %d records from %d sources", len(merged), len(source_files))
    log.info("=== run_all DONE ===")
    return merged


if __name__ == "__main__":
    records = run()
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(records, f, ensure_ascii=False, indent=2)
    log.info("Written -> %s (%d records)", OUTPUT_PATH, len(records))
