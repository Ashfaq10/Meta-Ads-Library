"""
Meta Ads Library Scraper — Data Models

Three dataclasses representing the structured data collected from the
Meta Ads Library.  Ad.to_dict() produces a fully flat dict suitable for
CSV or JSON export.
"""

import json
from dataclasses import dataclass, field, asdict
from typing import List, Optional


@dataclass
class AdCreative:
    """Creative content of a single ad."""

    body: Optional[str] = None
    title: Optional[str] = None
    caption: Optional[str] = None
    cta_text: Optional[str] = None
    link_url: Optional[str] = None
    image_urls: List[str] = field(default_factory=list)
    video_urls: List[str] = field(default_factory=list)


@dataclass
class AdTargeting:
    """Targeting parameters associated with an ad."""

    age_range: Optional[str] = None
    genders: Optional[str] = None
    locations: List[str] = field(default_factory=list)
    languages: List[str] = field(default_factory=list)


@dataclass
class Ad:
    """
    A single ad from the Meta Ads Library.

    All fields map to data available on the public library endpoint.
    Call to_dict() to obtain a flat dict for CSV / JSON export.
    """

    # Identity
    ad_id: Optional[str] = None
    ad_archive_id: Optional[str] = None

    # Page info
    page_id: Optional[str] = None
    page_name: Optional[str] = None
    page_url: Optional[str] = None

    # Status & dates
    is_active: Optional[bool] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None

    # Spend & impressions (Meta-provided ranges)
    spend_range: Optional[str] = None
    impressions_range: Optional[str] = None
    currency: Optional[str] = None

    # Classification
    ad_category: Optional[str] = None
    funding_entity: Optional[str] = None

    # Creative & targeting (nested)
    creative: AdCreative = field(default_factory=AdCreative)
    targeting: AdTargeting = field(default_factory=AdTargeting)

    # Distribution
    publisher_platforms: List[str] = field(default_factory=list)

    # Library link
    library_url: Optional[str] = None

    def to_dict(self) -> dict:
        """
        Return a flat dict with all nested fields lifted to the top level.

        List fields inside AdCreative and AdTargeting are JSON-serialised
        so every value is a scalar (CSV-safe).
        """
        d = asdict(self)

        # Flatten creative
        creative = d.pop("creative", {})
        for k, v in creative.items():
            d[f"creative_{k}"] = json.dumps(v) if isinstance(v, list) else v

        # Flatten targeting
        targeting = d.pop("targeting", {})
        for k, v in targeting.items():
            d[f"targeting_{k}"] = json.dumps(v) if isinstance(v, list) else v

        # Serialise remaining list fields
        for key in ("publisher_platforms",):
            if isinstance(d.get(key), list):
                d[key] = json.dumps(d[key])

        return d
