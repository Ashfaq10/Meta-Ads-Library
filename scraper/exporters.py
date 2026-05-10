"""
Meta Ads Library Scraper — Exporters

Serialises a list of Ad objects to CSV or JSON files.
Each function creates parent directories automatically and returns
the resolved Path of the written file.
"""

import csv
import json
import logging
from pathlib import Path
from typing import List

from .models import Ad

logger = logging.getLogger(__name__)


def export_json(ads: List[Ad], path: str, indent: int = 2) -> Path:
    """
    Write *ads* to a JSON file at *path*.

    Returns the resolved :class:`pathlib.Path` of the written file.
    """
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)

    records = [ad.to_dict() for ad in ads]
    with output.open("w", encoding="utf-8") as fh:
        json.dump(records, fh, ensure_ascii=False, indent=indent)

    logger.info("Exported %d ads → %s", len(ads), output.resolve())
    return output


def export_csv(ads: List[Ad], path: str) -> Path:
    """
    Write *ads* to a CSV file at *path*.

    Column names are the union of all keys across all records so that
    optional fields are always present in the header.
    Returns the resolved :class:`pathlib.Path` of the written file.
    """
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)

    if not ads:
        logger.warning("No ads to export — writing empty file.")
        output.write_text("", encoding="utf-8")
        return output

    records = [ad.to_dict() for ad in ads]
    # Union of all keys, preserving insertion order
    fieldnames = list(dict.fromkeys(k for rec in records for k in rec))

    with output.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(records)

    logger.info("Exported %d ads → %s", len(ads), output.resolve())
    return output
