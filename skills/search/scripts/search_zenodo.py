"""
search_zenodo.py - search WSI datasets on Zenodo via REST API.

Reads:  config/criteria.json
Writes: data/raw_results_zenodo.json
"""

import json
import logging
import sys
import time
from pathlib import Path

import requests

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[3]
CRITERIA_PATH = ROOT / "config" / "criteria.json"
OUTPUT_PATH   = ROOT / "data" / "raw_results_zenodo.json"

# ---------------------------------------------------------------------------
# API
# ---------------------------------------------------------------------------
BASE_URL  = "https://zenodo.org/api/records"
TIMEOUT   = 30
PAGE_SIZE = 25
MAX_PAGES = 4

logging.basicConfig(
    level=logging.INFO,
    format="[Zenodo] %(levelname)s %(message)s",
    stream=sys.stdout,
)
log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def load_search_phrases():
    """Returns list of (domain, phrase) pairs from criteria.json."""
    with open(CRITERIA_PATH, encoding="utf-8") as f:
        criteria = json.load(f)
    pairs = []
    for domain, phrases in criteria["search_terms"].items():
        for phrase in phrases:
            pairs.append((domain, phrase))
    return pairs


def get_json(url, params=None, retries=2):
    for attempt in range(1, retries + 1):
        try:
            r = requests.get(url, params=params, timeout=TIMEOUT)
            r.raise_for_status()
            return r.json()
        except requests.exceptions.Timeout:
            log.warning("Timeout %s (attempt %d/%d)", url, attempt, retries)
        except requests.exceptions.ConnectionError as e:
            log.warning("Connection error: %s (attempt %d/%d)", e, attempt, retries)
        except requests.exceptions.HTTPError as e:
            log.warning("HTTP error %s: %s", url, e)
            return None
        except Exception as e:
            log.error("Unexpected error: %s", e)
            return None
        if attempt < retries:
            time.sleep(2)
    return None


def search_zenodo(query):
    """Paginated fetch from Zenodo (type=dataset only)."""
    records = []
    for page in range(1, MAX_PAGES + 1):
        params = {
            "q":    query,
            "type": "dataset",
            "size": PAGE_SIZE,
            "page": page,
            "sort": "mostrecent",
        }
        data = get_json(BASE_URL, params=params)
        if not data:
            break
        hits  = data.get("hits", {}).get("hits", [])
        total = data.get("hits", {}).get("total", 0)
        if not hits:
            break
        records.extend(hits)
        log.info("  query='%s' page %d: got %d/%d", query, page, len(records), total)
        if len(records) >= total:
            break
        time.sleep(0.5)
    return records


def build_result(record, domain):
    meta   = record.get("metadata", {})
    files  = record.get("files", [])
    doi    = record.get("doi") or meta.get("doi")
    recid  = record.get("id") or record.get("record_id")

    creators = meta.get("creators", [])
    authors  = ", ".join(c.get("name", "") for c in creators[:3])
    if len(creators) > 3:
        authors += " et al."

    license_field = meta.get("license", "")
    if isinstance(license_field, dict):
        license_id = license_field.get("id", "")
    else:
        license_id = str(license_field) if license_field else ""

    return {
        "source": "zenodo",
        "raw_metadata": {
            "name":        meta.get("title", ""),
            "description": (meta.get("description", "") or "")[:500],
            "authors":     authors,
            "keywords":    meta.get("keywords", []),
            "file_count":  len(files),
            "file_types":  sorted({f.get("type", "") for f in files if f.get("type")}),
            "year":        meta.get("publication_date", "")[:4] if meta.get("publication_date") else None,
            "access":      meta.get("access_right", ""),
            "license":     license_id,
            "domain_hint": domain,
        },
        "source_url": f"https://zenodo.org/record/{recid}",
        "doi":        doi,
    }


# ---------------------------------------------------------------------------
# Core logic
# ---------------------------------------------------------------------------

def run():
    log.info("=== Zenodo search START ===")
    phrases = load_search_phrases()
    log.info("Search phrases: %d", len(phrases))

    seen_ids = set()
    results  = []

    for domain, phrase in phrases:
        log.info("Query [%s]: '%s'", domain, phrase)
        records = search_zenodo(phrase)
        new = 0
        for rec in records:
            uid = str(rec.get("id") or rec.get("record_id") or "")
            if uid and uid in seen_ids:
                continue
            seen_ids.add(uid)
            results.append(build_result(rec, domain))
            new += 1
        log.info("  New unique records: %d", new)
        time.sleep(0.5)

    log.info("=== Zenodo search DONE: %d unique records ===", len(results))
    return results


if __name__ == "__main__":
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    results = run()
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    log.info("Written -> %s (%d records)", OUTPUT_PATH, len(results))
