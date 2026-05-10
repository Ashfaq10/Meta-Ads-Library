"""
Meta Ads Library Scraper — Response Parser

Pure functions that convert raw API dicts into typed Ad objects.
No function here raises — all errors are logged as warnings.
"""

import logging
from typing import Any, Dict, List, Optional

from .models import Ad, AdCreative, AdTargeting

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Safe nested access
# ---------------------------------------------------------------------------

def _safe_get(obj: Any, *keys, default: Any = None) -> Any:
    """Safely traverse nested dicts/lists without raising."""
    for key in keys:
        if obj is None:
            return default
        if isinstance(obj, dict):
            obj = obj.get(key)
        elif isinstance(obj, list) and isinstance(key, int):
            obj = obj[key] if key < len(obj) else None
        else:
            return default
    return obj if obj is not None else default


# ---------------------------------------------------------------------------
# Field-level helpers
# ---------------------------------------------------------------------------

def _parse_spend_range(data: Dict) -> Optional[str]:
    """Return a human-readable spend range string, or None."""
    spend = data.get("spend") if isinstance(data.get("spend"), dict) else {}
    lower = spend.get("lower_bound")
    upper = spend.get("upper_bound")
    if lower is not None and upper is not None:
        return f"{lower}-{upper}"
    if lower is not None:
        return f">{lower}"
    return None


def _parse_impressions_range(data: Dict) -> Optional[str]:
    """Return a human-readable impressions range string, or None."""
    impr = data.get("impressions") if isinstance(data.get("impressions"), dict) else {}
    lower = impr.get("lower_bound")
    upper = impr.get("upper_bound")
    if lower is not None and upper is not None:
        return f"{lower}-{upper}"
    if lower is not None:
        return f">{lower}"
    return None


def _parse_creative(data: Dict) -> AdCreative:
    """Extract AdCreative from a raw ad dict."""
    bodies = data.get("ad_creative_bodies") or []
    titles = data.get("ad_creative_link_titles") or []
    captions = data.get("ad_creative_link_captions") or []

    image_urls: List[str] = []
    for img in data.get("ad_creative_images") or []:
        url = (
            img.get("original_image_url") or img.get("url")
            if isinstance(img, dict) else img
        )
        if url:
            image_urls.append(url)

    video_urls: List[str] = []
    for vid in data.get("ad_creative_videos") or []:
        url = (
            vid.get("video_hd_url") or vid.get("video_sd_url") or vid.get("url")
            if isinstance(vid, dict) else vid
        )
        if url:
            video_urls.append(url)

    return AdCreative(
        body=bodies[0] if bodies else None,
        title=titles[0] if titles else None,
        caption=captions[0] if captions else None,
        cta_text=_safe_get(data, "ad_creative_link_button_texts", 0),
        link_url=_safe_get(data, "ad_creative_link_urls", 0),
        image_urls=image_urls,
        video_urls=video_urls,
    )


def _parse_targeting(data: Dict) -> AdTargeting:
    """Extract AdTargeting from a raw ad dict."""
    target_ages = data.get("target_ages") or {}
    age_range: Optional[str] = None
    if isinstance(target_ages, dict) and (target_ages.get("min") or target_ages.get("max")):
        age_range = f"{target_ages.get('min', '?')}-{target_ages.get('max', '?')}"
    elif isinstance(target_ages, list) and target_ages:
        age_range = ", ".join(str(a) for a in target_ages)

    genders = data.get("target_gender") or []
    if isinstance(genders, list):
        genders_str: Optional[str] = ", ".join(genders) if genders else None
    else:
        genders_str = str(genders) if genders else None

    locations: List[str] = []
    for loc in data.get("target_locations") or []:
        name = (
            loc.get("name") or loc.get("country_code")
            if isinstance(loc, dict) else str(loc)
        )
        if name:
            locations.append(name)

    languages: List[str] = [str(lang) for lang in (data.get("languages") or [])]

    return AdTargeting(
        age_range=age_range,
        genders=genders_str,
        locations=locations,
        languages=languages,
    )


# ---------------------------------------------------------------------------
# Public parse functions
# ---------------------------------------------------------------------------

def parse_ad(raw: Dict) -> Optional[Ad]:
    """
    Parse a single raw ad dict into a typed Ad object.

    Never raises — malformed input is logged and an Ad with available
    fields is returned.
    """
    try:
        ad_archive_id = str(raw.get("ad_archive_id") or raw.get("id") or "")
        page_id = str(raw.get("page_id") or "")
        page_name = raw.get("page_name") or raw.get("byline")

        library_url = (
            f"https://www.facebook.com/ads/library/?id={ad_archive_id}"
            if ad_archive_id else None
        )

        return Ad(
            ad_id=raw.get("ad_id"),
            ad_archive_id=ad_archive_id or None,
            page_id=page_id or None,
            page_name=page_name,
            page_url=raw.get("page_profile_uri"),
            is_active=raw.get("is_active"),
            start_date=raw.get("ad_delivery_start_time"),
            end_date=raw.get("ad_delivery_stop_time"),
            spend_range=_parse_spend_range(raw),
            impressions_range=_parse_impressions_range(raw),
            currency=raw.get("currency"),
            ad_category=raw.get("ad_category") or raw.get("ad_type"),
            funding_entity=raw.get("funding_entity"),
            creative=_parse_creative(raw),
            targeting=_parse_targeting(raw),
            publisher_platforms=raw.get("publisher_platforms") or [],
            library_url=library_url,
        )
    except Exception as exc:
        logger.warning("Failed to parse ad: %s | keys=%s", exc, list(raw.keys()))
        return None


def parse_ads_response(data: Dict) -> List[Ad]:
    """
    Parse a full API response dict into a list of Ad objects.

    Handles result payloads keyed as ``"ads"``, ``"results"``, or ``"data"``.
    Silently skips non-dict entries in the result list.
    """
    results = (
        data.get("ads")
        or data.get("results")
        or data.get("data")
        or []
    )

    if isinstance(results, dict):
        # Some responses nest ads as {page_id: [ad, ...]}
        nested: List[Any] = []
        for v in results.values():
            if isinstance(v, list):
                nested.extend(v)
        results = nested

    ads: List[Ad] = []
    for raw in results:
        if not isinstance(raw, dict):
            continue
        ad = parse_ad(raw)
        if ad:
            ads.append(ad)
    return ads
