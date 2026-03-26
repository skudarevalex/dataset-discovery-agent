"""
search_manual.py - manually curated list of known WSI datasets.

Source: deep-research-report.md + domain expertise.
Reads:  nothing (hardcoded)
Writes: data/raw_results_manual.json
"""

import json
import logging
import sys
from pathlib import Path

ROOT        = Path(__file__).resolve().parents[3]
OUTPUT_PATH = ROOT / "data" / "raw_results_manual.json"

logging.basicConfig(
    level=logging.INFO,
    format="[manual] %(levelname)s %(message)s",
    stream=sys.stdout,
)
log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Hardcoded dataset list
# ---------------------------------------------------------------------------

DATASETS = [
    # -----------------------------------------------------------------------
    # HER2 IHC
    # -----------------------------------------------------------------------
    {
        "source": "manual",
        "raw_metadata": {
            "name": "HER2-IHC-40x-WSI",
            "description": (
                "107 whole slide images of HER2 IHC-stained breast cancer tissue "
                "at 40x magnification. Annotated with HER2 scores 0, 1+, 2+, 3+. "
                "WSI format, pathology slides."
            ),
            "wsi_count": 107,
            "modality": "IHC",
            "label_classes": ["0", "1+", "2+", "3+"],
            "access": "open",
            "license": "CC BY-SA",
            "domain_hint": "her2_ihc",
            "file_types": ["svs", "tiff"],
        },
        "source_url": "https://zenodo.org/record/15179608",
        "doi": "10.5281/zenodo.15179608",
    },
    {
        "source": "manual",
        "raw_metadata": {
            "name": "HER2-IHC-40x",
            "description": (
                "HER2 IHC breast cancer whole slide images at 40x magnification. "
                "IHC-stained WSI dataset for HER2 scoring classification. "
                "Pathology slides with HER2 labels."
            ),
            "wsi_count": None,
            "modality": "IHC",
            "label_classes": ["0", "1+", "2+", "3+"],
            "access": "open",
            "license": "CC BY-SA",
            "domain_hint": "her2_ihc",
            "file_types": ["svs", "tiff"],
        },
        "source_url": "https://zenodo.org/record/15179607",
        "doi": "10.5281/zenodo.15179607",
    },
    {
        "source": "manual",
        "raw_metadata": {
            "name": "HER2match",
            "description": (
                "17 paired whole slide images: H&E and HER2 IHC stains from the same "
                "breast cancer tissue blocks. Designed for H&E-to-IHC translation tasks. "
                "WSI pathology dataset with slide-level HER2 labels."
            ),
            "wsi_count": 17,
            "modality": "H&E + IHC",
            "label_classes": ["0", "1+", "2+", "3+"],
            "access": "open",
            "license": "CC BY-NC-SA 4.0",
            "domain_hint": "her2_ihc",
            "file_types": ["svs", "tiff"],
        },
        "source_url": "https://zenodo.org/record/15797050",
        "doi": "10.5281/zenodo.15797050",
    },
    {
        "source": "manual",
        "raw_metadata": {
            "name": "HER2 Scoring Contest Nottingham 2016",
            "description": (
                "HER2 scoring contest dataset from University of Nottingham 2016. "
                "Approximately 86 HER2 IHC whole slide images of breast cancer. "
                "Annotated with HER2 scores 0, 1+, 2+, 3+ by expert pathologists. "
                "WSI pathology benchmark dataset."
            ),
            "wsi_count": 86,
            "modality": "IHC",
            "label_classes": ["0", "1+", "2+", "3+"],
            "access": "registration",
            "license": "research only",
            "domain_hint": "her2_ihc",
            "file_types": ["svs"],
        },
        "source_url": "https://warwick.ac.uk/fac/cross_fac/tia/software/her2contest",
        "doi": None,
    },
    {
        "source": "manual",
        "raw_metadata": {
            "name": "ACROBAT",
            "description": (
                "Large multi-stain breast cancer WSI dataset including HER2 IHC, "
                "H&E, ER, PR stained whole slide images. "
                "Designed for stain registration and translation. "
                "Pathology slides with IHC annotations."
            ),
            "wsi_count": None,
            "modality": "H&E + IHC",
            "label_classes": [],
            "access": "open",
            "license": "CC BY 4.0",
            "domain_hint": "her2_ihc",
            "file_types": ["tiff"],
        },
        "source_url": "https://doi.org/10.48723/hgx2-6871",
        "doi": "10.48723/hgx2-6871",
    },

    # -----------------------------------------------------------------------
    # Lymph node metastasis
    # -----------------------------------------------------------------------
    {
        "source": "manual",
        "raw_metadata": {
            "name": "CAMELYON16",
            "description": (
                "400 whole slide images of sentinel lymph node sections from breast "
                "cancer patients. H&E stained pathology slides. "
                "Labels: normal vs metastasis at slide level and pixel level. "
                "Grand Challenge benchmark for lymph node metastasis detection in WSI."
            ),
            "wsi_count": 400,
            "modality": "H&E",
            "label_classes": ["negative", "macro"],
            "label_types": ["slide_level", "pixel_level"],
            "access": "open",
            "license": "CC0",
            "domain_hint": "lymph_node_metastasis",
            "file_types": ["tif"],
        },
        "source_url": "https://camelyon16.grand-challenge.org/",
        "doi": "10.5524/100439",
    },
    {
        "source": "manual",
        "raw_metadata": {
            "name": "CAMELYON17",
            "description": (
                "1000 whole slide images of sentinel lymph node sections from 100 "
                "breast cancer patients across 5 centers. H&E stained pathology slides. "
                "Labels: negative, micro, macro, ITC metastasis categories at slide level. "
                "Multi-center pN-staging WSI benchmark."
            ),
            "wsi_count": 1000,
            "modality": "H&E",
            "label_classes": ["negative", "micro", "macro", "ITC"],
            "label_types": ["slide_level", "pixel_level"],
            "access": "open",
            "license": "CC0",
            "domain_hint": "lymph_node_metastasis",
            "file_types": ["tif"],
        },
        "source_url": "https://camelyon17.grand-challenge.org/",
        "doi": "10.5524/100453",
    },
    {
        "source": "manual",
        "raw_metadata": {
            "name": "SLN-Breast (TCIA)",
            "description": (
                "130 whole slide images of sentinel lymph node biopsies from breast "
                "cancer patients. H&E stained histopathology slides from TCIA. "
                "Slide-level labels: metastasis positive or negative. "
                "WSI pathology dataset."
            ),
            "wsi_count": 130,
            "modality": "H&E",
            "label_classes": ["positive", "negative"],
            "label_types": ["slide_level"],
            "access": "open",
            "license": "CC BY 3.0",
            "domain_hint": "lymph_node_metastasis",
            "file_types": ["svs"],
        },
        "source_url": "https://doi.org/10.7937/tcia.2019.3xbn2jcc",
        "doi": "10.7937/tcia.2019.3xbn2jcc",
    },
    {
        "source": "manual",
        "raw_metadata": {
            "name": "Camelyon+ 2025",
            "description": (
                "Reprocessed and extended CAMELYON dataset with 1399 whole slide images "
                "of sentinel lymph node sections. H&E stained pathology slides. "
                "Pixel-level annotations for metastasis regions. "
                "Published in Scientific Data 2025. WSI histopathology benchmark."
            ),
            "wsi_count": 1399,
            "modality": "H&E",
            "label_classes": ["negative", "micro", "macro", "ITC"],
            "label_types": ["slide_level", "pixel_level"],
            "access": "open",
            "license": "CC BY 4.0",
            "domain_hint": "lymph_node_metastasis",
            "file_types": ["tif"],
        },
        "source_url": "https://doi.org/10.57760/sciencedb.16442",
        "doi": "10.57760/sciencedb.16442",
    },
]


def run() -> list[dict]:
    log.info("=== manual search START ===")
    log.info("Hardcoded datasets: %d", len(DATASETS))
    for d in DATASETS:
        wsi = d["raw_metadata"].get("wsi_count")
        log.info("  [%s] %s  wsi=%s  doi=%s",
                 d["raw_metadata"]["domain_hint"],
                 d["raw_metadata"]["name"],
                 wsi, d["doi"])
    log.info("=== manual search DONE ===")
    return DATASETS


if __name__ == "__main__":
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    results = run()
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    log.info("Written -> %s (%d records)", OUTPUT_PATH, len(results))
