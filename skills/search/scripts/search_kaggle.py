"""
search_kaggle.py - search WSI datasets on Kaggle via API.

Reads:  config/criteria.json  (for domain hints)
Writes: data/raw_results_kaggle.json

Requires env vars: KAGGLE_USERNAME, KAGGLE_KEY
"""

import json
import logging
import os
import sys
import time
from pathlib import Path

import requests

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parents[3] / ".env")
except ImportError:
    pass  # dotenv not installed — rely on env vars set manually

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
ROOT          = Path(__file__).resolve().parents[3]
CRITERIA_PATH = ROOT / "config" / "criteria.json"
OUTPUT_PATH   = ROOT / "data" / "raw_results_kaggle.json"

# ---------------------------------------------------------------------------
# API
# ---------------------------------------------------------------------------
BASE_URL  = "https://www.kaggle.com/api/v1/datasets/list"
TIMEOUT   = 30
PAGE_SIZE = 20   # Kaggle default max per page
MAX_PAGES = 3

# Fixed search queries — specific enough to avoid noise
SEARCH_QUERIES = [
    ("her2_ihc",              "HER2 IHC breast pathology WSI"),
    ("her2_ihc",              "HER2 immunohistochemistry whole slide"),
    ("her2_ihc",              "HER2 scoring breast cancer pathology"),
    ("lymph_node_metastasis", "lymph node metastasis breast CAMELYON"),
    ("lymph_node_metastasis", "lymph node metastasis whole slide pathology"),
    ("lymph_node_metastasis", "sentinel lymph node breast cancer WSI"),
]

logging.basicConfig(
    level=logging.INFO,
    format="[Kaggle] %(levelname)s %(message)s",
    stream=sys.stdout,
)
log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Auth
# ---------------------------------------------------------------------------

def get_headers_or_auth():
    """
    Supports two Kaggle auth formats:
    - New (2024+): KAGGLE_API_TOKEN=KGAT_...  → Authorization: Bearer header
    - Old:         KAGGLE_USERNAME + KAGGLE_KEY → HTTP Basic Auth tuple
    Returns (headers, auth) — one of them will be None.
    """
    # New token format
    api_token = os.environ.get("KAGGLE_API_TOKEN")
    if api_token:
        log.info("Using KAGGLE_API_TOKEN (Bearer).")
        return {"Authorization": f"Bearer {api_token}"}, None

    # Old username+key format
    username = os.environ.get("KAGGLE_USERNAME")
    key      = os.environ.get("KAGGLE_KEY")

    # Fallback: ~/.kaggle/kaggle.json
    if not username or not key:
        kaggle_json = Path.home() / ".kaggle" / "kaggle.json"
        if kaggle_json.exists():
            try:
                with open(kaggle_json, encoding="utf-8") as f:
                    creds = json.load(f)
                username = username or creds.get("username")
                key      = key      or creds.get("key")
                log.info("Loaded credentials from %s", kaggle_json)
            except Exception as e:
                log.warning("Failed to read %s: %s", kaggle_json, e)

    if username and key:
        log.info("Using KAGGLE_USERNAME + KAGGLE_KEY (Basic Auth).")
        return {}, (username, key)

    raise EnvironmentError(
        "Kaggle credentials not found.\n"
        "  Option 1 (new): set KAGGLE_API_TOKEN=KGAT_...\n"
        "  Option 2 (old): set KAGGLE_USERNAME + KAGGLE_KEY\n"
        "  Option 3:       place kaggle.json in ~/.kaggle/kaggle.json"
    )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def get_json(url, params=None, headers=None, auth=None, retries=2):
    for attempt in range(1, retries + 1):
        try:
            r = requests.get(url, params=params, headers=headers, auth=auth, timeout=TIMEOUT)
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


def search_kaggle(query, headers, auth):
    """Paginated search against Kaggle datasets API."""
    records = []
    for page in range(1, MAX_PAGES + 1):
        params = {
            "search":   query,
            "page":     page,
            "pageSize": PAGE_SIZE,
            "sortBy":   "relevance",
            "fileType": "all",
        }
        data = get_json(BASE_URL, params=params, headers=headers, auth=auth)
        if not data or not isinstance(data, list):
            break
        records.extend(data)
        log.info("  query='%s' page %d: got %d total so far", query, page, len(records))
        if len(data) < PAGE_SIZE:
            break
        time.sleep(0.5)
    return records


def build_result(record, domain):
    ref    = record.get("ref", "")          # "owner/dataset-slug"
    title  = record.get("title", "") or ref
    desc   = record.get("subtitle", "") or ""
    tags   = [t.get("name", "") for t in record.get("tags", [])]
    size   = record.get("totalBytes")
    files  = record.get("fileCount")
    dl     = record.get("downloadCount", 0)
    votes  = record.get("voteCount", 0)
    last_updated = record.get("lastUpdated", "")[:10] if record.get("lastUpdated") else None

    return {
        "source": "kaggle",
        "raw_metadata": {
            "name":         title,
            "description":  desc,
            "tags":         tags,
            "file_count":   files,
            "total_bytes":  size,
            "downloads":    dl,
            "votes":        votes,
            "last_updated": last_updated,
            "domain_hint":  domain,
        },
        "source_url": f"https://www.kaggle.com/datasets/{ref}",
        "doi":        None,
    }


# ---------------------------------------------------------------------------
# Core logic
# ---------------------------------------------------------------------------

def run():
    log.info("=== Kaggle search START ===")
    try:
        headers, auth = get_headers_or_auth()
    except EnvironmentError as e:
        log.error("%s", e)
        return []

    seen_refs = set()
    results   = []

    for domain, query in SEARCH_QUERIES:
        log.info("Query [%s]: '%s'", domain, query)
        records = search_kaggle(query, headers, auth)
        new = 0
        for rec in records:
            ref = rec.get("ref", "")
            if ref and ref in seen_refs:
                continue
            seen_refs.add(ref)
            results.append(build_result(rec, domain))
            new += 1
        log.info("  New unique records: %d", new)
        time.sleep(0.5)

    log.info("=== Kaggle search DONE: %d unique records ===", len(results))
    return results


if __name__ == "__main__":
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    results = run()
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    log.info("Written -> %s (%d records)", OUTPUT_PATH, len(results))
