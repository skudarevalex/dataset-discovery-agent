"""
filter_datasets.py - apply inclusion/rejection rules and deduplicate.

Reads:  data/parsed.json + config/criteria.json
Writes: data/datasets.json
"""

import json
import logging
import re
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
ROOT         = Path(__file__).resolve().parents[3]
PARSED_PATH  = ROOT / "data" / "parsed.json"
CRITERIA_PATH= ROOT / "config" / "criteria.json"
OUTPUT_PATH  = ROOT / "data" / "datasets.json"

logging.basicConfig(
    level=logging.INFO,
    format="[filter] %(levelname)s %(message)s",
    stream=sys.stdout,
)
log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Rejection reasons (for stats)
# ---------------------------------------------------------------------------
REASON_OTHER       = "domain=other"
REASON_HER2_MOD    = "her2_ihc: modality not IHC"
REASON_HER2_NOISE  = "her2_ihc: noise keywords (RNA/MRI/radiol/etc)"
REASON_LN_MOD      = "lymph_node: radiology modality"
REASON_LN_NO_PATH  = "lymph_node: no pathology signal"
REASON_DEDUP       = "duplicate"

# Noise keywords for HER2 that indicate non-IHC datasets
HER2_NOISE_PATTERN = re.compile(
    r"\bexpression\b|\bRNA\b|\bgene\b|\bmRNA\b|\bDCE\b|\bMRI\b|\b\bCT\b|\bradiol",
    re.IGNORECASE,
)

# Pathology signal required for lymph node
LN_PATH_PATTERN = re.compile(
    r"\bslide\b|\bpathol|\bhistol|\bWSI\b|\bH&E\b|\bstain|\bIHC\b"
    r"|\bcamelyon\b|\bsentinel\b|\blymph.node\b|\bSLN\b|\bbiopsy\b",
    re.IGNORECASE,
)

# Radiology modalities to reject for lymph node
LN_BAD_MODALITIES = {"MR", "CT", "MG", "PT", "CR", "PET"}


# ---------------------------------------------------------------------------
# Filter logic
# ---------------------------------------------------------------------------

def _text(record: dict) -> str:
    """Combined searchable text from name + notes + source_url."""
    name  = record.get("name", "") or ""
    notes = record.get("notes", "") or ""
    url   = record.get("source_url", "") or ""
    return (name + " " + notes + " " + url).lower()


def check_her2_ihc(record: dict) -> str | None:
    """Returns rejection reason or None if accepted."""
    modality = (record.get("modality") or "").lower()
    text = _text(record)

    # Must have IHC signal in modality
    if not re.search(r"ihc|immunohistochem", modality):
        return REASON_HER2_MOD

    # Must not be a genomics/radiology dataset
    name_desc = (record.get("name", "") or "") + " " + (record.get("notes", "") or "")
    if HER2_NOISE_PATTERN.search(name_desc):
        return REASON_HER2_NOISE

    return None  # accepted


def check_lymph_node(record: dict) -> str | None:
    """Returns rejection reason or None if accepted."""
    modality = (record.get("modality") or "")

    # Reject pure radiology modalities
    # modality may be "MR, SEG" — check each token
    mod_tokens = {m.strip() for m in modality.split(",")} if modality else set()
    if mod_tokens and mod_tokens.issubset(LN_BAD_MODALITIES | {"SEG", "SR", "KO", "OT"}):
        return REASON_LN_MOD

    # Must have at least one pathology signal in name/notes
    name_desc = (record.get("name", "") or "") + " " + (record.get("notes", "") or "")
    if not LN_PATH_PATTERN.search(name_desc):
        return REASON_LN_NO_PATH

    return None  # accepted


# ---------------------------------------------------------------------------
# Deduplication
# ---------------------------------------------------------------------------

def _field_count(record: dict) -> int:
    """Count non-null, non-empty fields — used to prefer richer records."""
    return sum(
        1 for v in record.values()
        if v is not None and v != "" and v != [] and v != {}
    )


def deduplicate(records: list[dict]) -> tuple[list[dict], int]:
    """
    Dedup by doi first, then by id.
    When collision — keep record with more filled fields.
    Returns (deduped_list, n_removed).
    """
    by_doi: dict[str, dict] = {}
    by_id:  dict[str, dict] = {}
    removed = 0

    for rec in records:
        doi = rec.get("doi")
        rid = rec.get("id", "")

        # --- DOI dedup ---
        if doi:
            if doi in by_doi:
                existing = by_doi[doi]
                if _field_count(rec) > _field_count(existing):
                    by_doi[doi] = rec
                removed += 1
                continue
            by_doi[doi] = rec
            continue

        # --- ID dedup (only for records without doi) ---
        if rid:
            if rid in by_id:
                existing = by_id[rid]
                if _field_count(rec) > _field_count(existing):
                    by_id[rid] = rec
                removed += 1
                continue
            by_id[rid] = rec

    result = list(by_doi.values()) + list(by_id.values())
    return result, removed


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def run() -> list[dict]:
    log.info("=== filter START ===")

    with open(PARSED_PATH, encoding="utf-8") as f:
        records = json.load(f)
    log.info("Input records: %d", len(records))

    reasons: dict[str, int] = {}
    accepted: list[dict] = []

    for rec in records:
        domain = rec.get("domain", "other")

        # STEP 1 — reject domain=other immediately
        if domain == "other":
            reasons[REASON_OTHER] = reasons.get(REASON_OTHER, 0) + 1
            continue

        # STEP 2 — her2_ihc rules
        if domain == "her2_ihc":
            reason = check_her2_ihc(rec)
            if reason:
                reasons[reason] = reasons.get(reason, 0) + 1
                continue

        # STEP 3 — lymph_node_metastasis rules
        if domain == "lymph_node_metastasis":
            reason = check_lymph_node(rec)
            if reason:
                reasons[reason] = reasons.get(reason, 0) + 1
                continue

        accepted.append(rec)

    log.info("After domain/quality filter: %d accepted", len(accepted))

    # STEP 4 — deduplicate
    deduped, n_removed = deduplicate(accepted)
    reasons[REASON_DEDUP] = n_removed
    log.info("After deduplication: %d records (%d duplicates removed)", len(deduped), n_removed)

    # --- Stats ---
    log.info("--- Rejection breakdown ---")
    total_rejected = sum(reasons.values())
    for reason, count in sorted(reasons.items(), key=lambda x: -x[1]):
        log.info("  %-45s %d", reason, count)
    log.info("  %-45s %d", "TOTAL rejected", total_rejected)

    log.info("--- Final dataset ---")
    from collections import Counter
    domain_counts = Counter(r["domain"] for r in deduped)
    for domain, count in domain_counts.most_common():
        log.info("  %-30s %d", domain, count)

    log.info("=== filter DONE: %d datasets ===", len(deduped))
    return deduped


if __name__ == "__main__":
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    datasets = run()

    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(datasets, f, ensure_ascii=False, indent=2)
    log.info("Written -> %s (%d records)", OUTPUT_PATH, len(datasets))

    # Print final list
    print("\n=== FINAL DATASETS ===")
    for r in datasets:
        print(f"  [{r['domain']}] {r['name'][:60]}")
        print(f"    doi={r['doi']} | hosting={r['hosting']} | modality={r['modality']}")
