"""
search_huggingface.py - search WSI datasets on HuggingFace Hub via API.

Reads:  config/criteria.json  (for domain hints)
Writes: data/raw_results_huggingface.json

Optional env var: HF_TOKEN (increases rate limit)
"""

import json
import logging
import os
import sys
import time
from pathlib import Path

import requests

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
ROOT          = Path(__file__).resolve().parents[3]
CRITERIA_PATH = ROOT / "config" / "criteria.json"
OUTPUT_PATH   = ROOT / "data" / "raw_results_huggingface.json"

# ---------------------------------------------------------------------------
# API
# ---------------------------------------------------------------------------
BASE_URL  = "https://huggingface.co/api/datasets"
TIMEOUT   = 30
PAGE_SIZE = 30
MAX_PAGES = 4

# HF search only works with short single/two-word queries
SEARCH_QUERIES = [
    ("her2_ihc",              "HER2"),
    ("her2_ihc",              "histology"),
    ("her2_ihc",              "immunohistochemistry"),
    ("her2_ihc",              "IHC"),
    ("lymph_node_metastasis", "camelyon"),
    ("lymph_node_metastasis", "lymph node"),
    ("lymph_node_metastasis", "metastasis"),
    ("lymph_node_metastasis", "pathology"),
]

logging.basicConfig(
    level=logging.INFO,
    format="[HuggingFace] %(levelname)s %(message)s",
    stream=sys.stdout,
)
log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def get_headers():
    token = os.environ.get("HF_TOKEN")
    headers = {"Accept": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
        log.info("Using HF_TOKEN for authentication.")
    return headers


def get_json(url, params=None, headers=None, retries=2):
    for attempt in range(1, retries + 1):
        try:
            r = requests.get(url, params=params, headers=headers, timeout=TIMEOUT)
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


def search_hf(query, headers):
    """
    HuggingFace datasets API — only short (1-2 word) queries work.
    No pagination offset; limit capped at PAGE_SIZE.
    """
    params = {
        "search": query,
        "limit":  PAGE_SIZE,
    }
    data = get_json(BASE_URL, params=params, headers=headers)
    if not data or not isinstance(data, list):
        return []
    log.info("  query='%s': got %d results", query, len(data))
    return data


def build_result(record, domain):
    dataset_id  = record.get("id", "")
    tags        = record.get("tags", []) or []
    # description is a top-level field in the API response
    description = (record.get("description") or "")[:500]
    downloads   = record.get("downloads", 0) or 0
    likes       = record.get("likes", 0) or 0
    last_modified = (record.get("lastModified") or "")[:10] or None

    license_tag = next((t.replace("license:", "") for t in tags if t.startswith("license:")), "")
    task_tags   = [t.replace("task_categories:", "") for t in tags if t.startswith("task_categories:")]

    return {
        "source": "huggingface",
        "raw_metadata": {
            "name":            dataset_id,
            "description":     description,
            "tags":            tags,
            "task_categories": task_tags,
            "downloads":       downloads,
            "likes":           likes,
            "last_updated":    last_modified,
            "domain_hint":     domain,
        },
        "source_url": f"https://huggingface.co/datasets/{dataset_id}",
        "doi":        None,
    }


# ---------------------------------------------------------------------------
# Core logic
# ---------------------------------------------------------------------------

def run():
    log.info("=== HuggingFace search START ===")
    headers = get_headers()

    seen_ids = set()
    results  = []

    for domain, query in SEARCH_QUERIES:
        log.info("Query [%s]: '%s'", domain, query)
        records = search_hf(query, headers)
        new = 0
        for rec in records:
            uid = rec.get("id") or rec.get("_id") or ""
            if uid and uid in seen_ids:
                continue
            seen_ids.add(uid)
            results.append(build_result(rec, domain))
            new += 1
        log.info("  Total new unique records: %d", new)
        time.sleep(0.5)

    log.info("=== HuggingFace search DONE: %d unique records ===", len(results))
    return results


if __name__ == "__main__":
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    results = run()
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    log.info("Written -> %s (%d records)", OUTPUT_PATH, len(results))
