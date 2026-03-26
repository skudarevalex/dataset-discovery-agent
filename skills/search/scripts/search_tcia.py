"""
search_tcia.py - search WSI datasets in TCIA via NBIA REST API.

Reads:  config/criteria.json
Writes: data/raw_results_tcia.json
"""

import json
import logging
import sys
import time
from pathlib import Path

import requests

# ---------------------------------------------------------------------------
# Paths (script is at skills/search/scripts/, project root is 3 levels up)
# ---------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parents[3]
CRITERIA_PATH = ROOT / "config" / "criteria.json"
OUTPUT_PATH   = ROOT / "data" / "raw_results_tcia.json"

# ---------------------------------------------------------------------------
# API
# ---------------------------------------------------------------------------
BASE_URL = "https://services.cancerimagingarchive.net/nbia-api/services/v1"
TIMEOUT  = 30

logging.basicConfig(
    level=logging.INFO,
    format="[TCIA] %(levelname)s %(message)s",
    stream=sys.stdout,
)
log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def load_keywords() -> list:
    """Extract unique words from criteria.json search_terms."""
    with open(CRITERIA_PATH, encoding="utf-8") as f:
        criteria = json.load(f)
    words = set()
    for term_list in criteria["search_terms"].values():
        for phrase in term_list:
            for word in phrase.lower().split():
                if len(word) > 3:
                    words.add(word)
    # Anchor keywords important for TCIA filtering
    words.update({"breast", "her2", "lymph", "ihc", "camelyon",
                  "patholog", "metastas", "immunohistochem"})
    return list(words)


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


def matches(text, keywords):
    t = text.lower()
    return any(kw in t for kw in keywords)


# ---------------------------------------------------------------------------
# Core logic
# ---------------------------------------------------------------------------

def fetch_all_collections():
    log.info("Fetching all TCIA collections...")
    data = get_json(f"{BASE_URL}/getCollectionValues")
    if not data:
        log.error("Failed to fetch collections.")
        return []
    names = [item.get("Collection", "") for item in data if item.get("Collection")]
    log.info("Total collections: %d", len(names))
    return names


def fetch_series_for_collection(collection):
    data = get_json(f"{BASE_URL}/getSeries", params={"Collection": collection})
    return data if isinstance(data, list) else []


def build_result(collection, series):
    modalities    = sorted({s.get("Modality", "")        for s in series if s.get("Modality")})
    manufacturers = sorted({s.get("Manufacturer", "")    for s in series if s.get("Manufacturer")})
    body_parts    = sorted({s.get("BodyPartExamined", "") for s in series if s.get("BodyPartExamined")})

    slug = collection.lower().replace(" ", "-").replace("_", "-")
    return {
        "source": "tcia",
        "raw_metadata": {
            "name": collection,
            "description": (
                f"TCIA collection. Modalities: {', '.join(modalities) or 'unknown'}. "
                f"Body parts: {', '.join(body_parts) or 'unknown'}."
            ),
            "series_count": len(series),
            "modalities": modalities,
            "manufacturers": manufacturers,
            "body_parts": body_parts,
        },
        "source_url": f"https://www.cancerimagingarchive.net/collection/{slug}/",
        "doi": None,
    }


def run():
    log.info("=== TCIA search START ===")
    keywords = load_keywords()
    log.info("Keywords (%d): %s", len(keywords), sorted(keywords))

    collections = fetch_all_collections()
    relevant = [c for c in collections if matches(c, keywords)]
    log.info("Collections after keyword filter: %d", len(relevant))

    results = []
    for i, col in enumerate(relevant, 1):
        log.info("[%d/%d] %s", i, len(relevant), col)
        series = fetch_series_for_collection(col)
        results.append(build_result(col, series))
        time.sleep(0.3)

    log.info("=== TCIA search DONE: %d records ===", len(results))
    return results


if __name__ == "__main__":
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    results = run()
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    log.info("Written -> %s (%d records)", OUTPUT_PATH, len(results))
