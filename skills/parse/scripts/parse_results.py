"""
parse_results.py - normalize raw search results to unified output schema.

Reads:  data/raw_results_zenodo.json  (and raw_results_tcia.json if present)
Writes: data/parsed.json
"""

import json
import logging
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
ROOT        = Path(__file__).resolve().parents[3]
OUTPUT_PATH = ROOT / "data" / "parsed.json"

RAW_FILES = [
    ROOT / "data" / "raw_results_zenodo.json",
    ROOT / "data" / "raw_results_tcia.json",
    ROOT / "data" / "raw_results_kaggle.json",
    ROOT / "data" / "raw_results_huggingface.json",
    ROOT / "data" / "raw_results_manual.json",
]

logging.basicConfig(
    level=logging.INFO,
    format="[parse] %(levelname)s %(message)s",
    stream=sys.stdout,
)
log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# HTML stripper
# ---------------------------------------------------------------------------

class _HTMLStripper(HTMLParser):
    def __init__(self):
        super().__init__()
        self._parts = []

    def handle_data(self, data):
        self._parts.append(data)

    def get_text(self):
        return " ".join(self._parts)


def strip_html(text: str) -> str:
    if not text:
        return ""
    stripper = _HTMLStripper()
    try:
        stripper.feed(text)
        return re.sub(r"\s+", " ", stripper.get_text()).strip()
    except Exception:
        # fallback: naive tag removal
        return re.sub(r"<[^>]+>", " ", text).strip()


# ---------------------------------------------------------------------------
# Slugify
# ---------------------------------------------------------------------------

def slugify(text: str, max_len: int = 60) -> str:
    text = text.lower()
    text = re.sub(r"[^a-z0-9]+", "-", text)
    text = text.strip("-")
    return text[:max_len].rstrip("-")


# ---------------------------------------------------------------------------
# Domain classifier
# ---------------------------------------------------------------------------

def classify_domain(name: str, description: str) -> str:
    combined = (name + " " + description).lower()

    her2_signal = bool(re.search(r"\bher[\-\s]?2\b|her2", combined))
    ihc_signal  = bool(re.search(r"\bihc\b|immunohistochem|immunostain", combined))
    wsi_signal  = bool(re.search(r"\bwsi\b|whole[\s\-]slide|pathol|histol|\bslide\b", combined))

    ln_signal   = bool(re.search(r"lymph[\s\-]node|camelyon|sentinel", combined))
    meta_signal = bool(re.search(r"metastas|breast\s+cancer|carcinoma|tumor", combined))

    if (her2_signal and ihc_signal) or (her2_signal and wsi_signal):
        return "her2_ihc"
    if ln_signal and (meta_signal or wsi_signal):
        return "lymph_node_metastasis"
    return "other"


# ---------------------------------------------------------------------------
# WSI count extractor
# ---------------------------------------------------------------------------

# Patterns ordered from most specific to least specific
_WSI_PATTERNS = [
    # "107 WSIs" / "400 WSI" / "107 whole slide images"
    r"(\d[\d,]*)\s*(?:WSIs?|whole[\s\-]slide\s+images?)",
    # "400 slides"
    r"(\d[\d,]*)\s+slides?\b",
    # "a dataset of 400 images" — only if "WSI" or "slide" nearby in sentence
    r"dataset\s+of\s+(\d[\d,]*)\s+(?:images?|scans?)",
    # "contains 400 pathological" — loose
    r"contains?\s+(\d[\d,]*)\s+(?:patholog|histolog|tissue)",
]

def extract_wsi_count(description: str) -> int | None:
    for pattern in _WSI_PATTERNS:
        m = re.search(pattern, description, re.IGNORECASE)
        if m:
            try:
                return int(m.group(1).replace(",", ""))
            except ValueError:
                continue
    return None


# ---------------------------------------------------------------------------
# Modality detector
# ---------------------------------------------------------------------------

def detect_modality(description: str) -> str | None:
    text = description.lower()
    has_ihc = bool(re.search(r"\bihc\b|immunohistochem", text))
    has_he  = bool(re.search(r"h&e|h&amp;e|hematoxylin", text))

    if has_ihc and has_he:
        return "H&E + IHC"
    if has_ihc:
        return "IHC"
    if has_he:
        return "H&E"
    return None


# ---------------------------------------------------------------------------
# Per-source normalizers
# ---------------------------------------------------------------------------

def normalize_zenodo(record: dict) -> dict:
    meta  = record.get("raw_metadata", {})
    desc_raw  = meta.get("description", "") or ""
    desc_clean = strip_html(desc_raw)
    name  = meta.get("name", "") or ""

    domain   = classify_domain(name, desc_clean)
    modality = detect_modality(desc_clean)
    wsi_count = extract_wsi_count(desc_clean)

    # access mapping: zenodo uses "open"/"restricted"/"embargoed"/"closed"
    access_raw = meta.get("access", "") or ""
    if access_raw in ("open",):
        access = "open"
    elif access_raw in ("embargoed",):
        access = "registration"
    else:
        access = access_raw  # restricted / closed → pass through for filter

    # year
    year_raw = meta.get("year")
    year = int(year_raw) if year_raw and str(year_raw).isdigit() else None

    return {
        "id":            slugify(name) or slugify(record.get("doi", "") or ""),
        "name":          name,
        "domain":        domain,
        "task_types":    [],          # cannot infer reliably at parse stage
        "wsi_count":     wsi_count,
        "label_types":   [],
        "label_classes": [],
        "modality":      modality,
        "access":        access,
        "license":       meta.get("license", "") or "",
        "source_url":    record.get("source_url", ""),
        "doi":           record.get("doi"),
        "hosting":       "Zenodo",
        "year":          year,
        "last_updated":  None,
        "notes":         f"keywords: {', '.join(meta.get('keywords', []))}" if meta.get("keywords") else "",
    }


def normalize_tcia(record: dict) -> dict:
    meta = record.get("raw_metadata", {})
    name = meta.get("name", "") or ""
    desc = meta.get("description", "") or ""

    # TCIA modalities: SM = Slide Microscopy (digital pathology)
    modalities = meta.get("modalities", [])
    if "SM" in modalities:
        modality = "WSI"
    elif "IHC" in modalities:
        modality = "IHC"
    else:
        modality = ", ".join(modalities) if modalities else None

    domain   = classify_domain(name, desc)
    wsi_count = meta.get("series_count")  # series ≈ slides for TCIA pathology

    return {
        "id":            slugify(name),
        "name":          name,
        "domain":        domain,
        "task_types":    [],
        "wsi_count":     wsi_count,
        "label_types":   [],
        "label_classes": [],
        "modality":      modality,
        "access":        "open",      # TCIA collections are generally open
        "license":       "",
        "source_url":    record.get("source_url", ""),
        "doi":           record.get("doi"),
        "hosting":       "TCIA",
        "year":          None,
        "last_updated":  None,
        "notes":         f"body_parts: {', '.join(meta.get('body_parts', []))}",
    }


def normalize_kaggle(record: dict) -> dict:
    meta = record.get("raw_metadata", {})
    name = meta.get("name", "") or ""
    desc = meta.get("description", "") or ""
    tags = meta.get("tags", [])

    domain   = classify_domain(name, desc + " " + " ".join(tags))
    modality = detect_modality(desc + " " + " ".join(tags))
    wsi_count = extract_wsi_count(desc)

    last_updated = meta.get("last_updated")
    year = int(last_updated[:4]) if last_updated and len(last_updated) >= 4 else None

    return {
        "id":            slugify(name),
        "name":          name,
        "domain":        domain,
        "task_types":    [],
        "wsi_count":     wsi_count,
        "label_types":   [],
        "label_classes": [],
        "modality":      modality,
        "access":        "open",   # Kaggle public datasets are open
        "license":       "",
        "source_url":    record.get("source_url", ""),
        "doi":           record.get("doi"),
        "hosting":       "Kaggle",
        "year":          year,
        "last_updated":  last_updated,
        "notes":         f"tags: {', '.join(tags)}" if tags else "",
    }


def normalize_huggingface(record: dict) -> dict:
    meta  = record.get("raw_metadata", {})
    name  = meta.get("name", "") or ""
    desc  = meta.get("description", "") or ""
    tags  = meta.get("tags", [])
    tasks = meta.get("task_categories", [])

    domain   = classify_domain(name, desc + " " + " ".join(tags))
    modality = detect_modality(desc + " " + " ".join(tags))
    wsi_count = extract_wsi_count(desc)

    # License from tags
    license_tag = next((t.replace("license:", "") for t in tags if t.startswith("license:")), "")

    last_updated = meta.get("last_updated")
    year = int(last_updated[:4]) if last_updated and len(last_updated) >= 4 else None

    return {
        "id":            slugify(name),
        "name":          name,
        "domain":        domain,
        "task_types":    tasks,
        "wsi_count":     wsi_count,
        "label_types":   [],
        "label_classes": [],
        "modality":      modality,
        "access":        "open",
        "license":       license_tag,
        "source_url":    record.get("source_url", ""),
        "doi":           record.get("doi"),
        "hosting":       "HuggingFace",
        "year":          year,
        "last_updated":  last_updated,
        "notes":         f"tags: {', '.join(tags[:10])}" if tags else "",
    }


def normalize_manual(record: dict) -> dict:
    meta = record.get("raw_metadata", {})
    name = meta.get("name", "") or ""
    desc = meta.get("description", "") or ""

    # Manual entries have explicit fields — trust them directly
    domain = classify_domain(name, desc)  # still classify for consistency
    # but fallback to domain_hint if classifier misses
    if domain == "other" and meta.get("domain_hint") in ("her2_ihc", "lymph_node_metastasis"):
        domain = meta["domain_hint"]

    modality  = meta.get("modality")
    wsi_count = meta.get("wsi_count") or extract_wsi_count(desc)

    year_raw = meta.get("year")
    year = int(year_raw) if year_raw and str(year_raw).isdigit() else None

    return {
        "id":            slugify(name),
        "name":          name,
        "domain":        domain,
        "task_types":    [],
        "wsi_count":     wsi_count,
        "label_types":   meta.get("label_types", []),
        "label_classes": meta.get("label_classes", []),
        "modality":      modality,
        "access":        meta.get("access", ""),
        "license":       meta.get("license", ""),
        "source_url":    record.get("source_url", ""),
        "doi":           record.get("doi"),
        "hosting":       "manual",
        "year":          year,
        "last_updated":  None,
        "notes":         desc,   # carry description forward for filter signal
    }


NORMALIZERS = {
    "zenodo":      normalize_zenodo,
    "tcia":        normalize_tcia,
    "kaggle":      normalize_kaggle,
    "huggingface": normalize_huggingface,
    "manual":      normalize_manual,
}


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def load_raw_files() -> list[dict]:
    all_records = []
    for path in RAW_FILES:
        if not path.exists():
            log.warning("Raw file not found, skipping: %s", path.name)
            continue
        with open(path, encoding="utf-8") as f:
            records = json.load(f)
        log.info("Loaded %d records from %s", len(records), path.name)
        all_records.extend(records)
    return all_records


def run() -> list[dict]:
    log.info("=== parse START ===")
    raw = load_raw_files()
    log.info("Total raw records: %d", len(raw))

    parsed = []
    skipped = 0
    for record in raw:
        source = record.get("source", "")
        normalizer = NORMALIZERS.get(source)
        if not normalizer:
            log.warning("Unknown source '%s', skipping.", source)
            skipped += 1
            continue
        try:
            parsed.append(normalizer(record))
        except Exception as e:
            log.warning("Failed to normalize record (source=%s, name=%s): %s",
                        source, record.get("raw_metadata", {}).get("name", "?"), e)
            skipped += 1

    log.info("Parsed: %d  |  Skipped: %d", len(parsed), skipped)

    # --- Stats ---
    from collections import Counter
    domain_counts = Counter(r["domain"] for r in parsed)
    wsi_not_null  = sum(1 for r in parsed if r["wsi_count"] is not None)
    modality_counts = Counter(r["modality"] for r in parsed)

    log.info("--- Domain distribution ---")
    for domain, count in domain_counts.most_common():
        log.info("  %-30s %d", domain, count)

    log.info("--- Modality distribution ---")
    for mod, count in modality_counts.most_common():
        log.info("  %-20s %d", str(mod), count)

    log.info("Records with wsi_count != null: %d / %d", wsi_not_null, len(parsed))
    log.info("=== parse DONE ===")
    return parsed


if __name__ == "__main__":
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    parsed = run()
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(parsed, f, ensure_ascii=False, indent=2)
    log.info("Written -> %s (%d records)", OUTPUT_PATH, len(parsed))
