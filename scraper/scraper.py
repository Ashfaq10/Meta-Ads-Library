"""
Meta Ads Library Scraper — Core Scraper

Uses the official Meta Graph API ads_archive endpoint:
    https://graph.facebook.com/v19.0/ads_archive

This endpoint is publicly accessible with a free access token
(no cookies, no login flow, no bot detection).

Handles:
  • Three search modes: keyword, page_url, page_slug
  • Cursor-based pagination (paging.cursors.after)
  • 429 rate-limit retries
  • Memory-efficient generator (iter_ads)
"""

import json
import logging
import re
import time
from typing import Any, Dict, Iterator, List, Optional
from urllib.parse import urlparse

import requests

from .client import MetaAdsClient, GRAPH_API_BASE
from .models import Ad
from .parser import parse_ad

logger = logging.getLogger(__name__)

# All fields to request from the Graph API ads_archive endpoint
AD_FIELDS: str = ",".join([
    "id",
    "ad_creation_time",
    "ad_creative_bodies",
    "ad_creative_link_captions",
    "ad_creative_link_descriptions",
    "ad_creative_link_titles",
    "ad_delivery_start_time",
    "ad_delivery_stop_time",
    "ad_snapshot_url",
    "currency",
    "impressions",
    "page_id",
    "page_name",
    "publisher_platforms",
    "spend",
    "bylines",
    "target_ages",
    "target_gender",
    "target_locations",
    "languages",
])


# ---------------------------------------------------------------------------
# Module-level helpers
# ---------------------------------------------------------------------------

def _extract_page_slug(page_input: str) -> str:
    """
    Accept a full Facebook URL or a bare slug; return the slug portion.

    Examples::

        https://www.facebook.com/cocacola  →  cocacola
        facebook.com/pages/brand/123       →  pages/brand/123
        cocacola                           →  cocacola
    """
    page_input = page_input.strip()
    if "facebook.com" in page_input:
        parsed = urlparse(
            page_input if "://" in page_input else "https://" + page_input
        )
        path = parsed.path.lstrip("/")
        return path or page_input
    return page_input


def _extract_page_id(page_input: str) -> Optional[str]:
    """Return the first 10+-digit numeric ID found in *page_input*, or None."""
    match = re.search(r"/(\d{10,})", page_input)
    return match.group(1) if match else None


# ---------------------------------------------------------------------------
# Scraper class
# ---------------------------------------------------------------------------

class MetaAdsScraper:
    """
    Scrapes the Meta Ads Library via the official Graph API.

    Three mutually exclusive search modes:

    1. **keyword**   — free-text search across all ads
    2. **page_url**  — all ads from a specific Facebook page (by URL)
    3. **page_slug** — all ads from a specific Facebook page (by slug)

    Usage::

        with MetaAdsScraper(access_token="YOUR_TOKEN") as scraper:
            ads = scraper.search(keyword="running shoes", limit=200)

        # Memory-efficient streaming for large scrapes:
        for ad in scraper.iter_ads(keyword="coffee", limit=1000):
            print(ad.page_name, ad.creative.body)

    Get a free token at: https://developers.facebook.com/tools/explorer/
    """

    ADS_ARCHIVE_URL: str = f"{GRAPH_API_BASE}/ads_archive"

    def __init__(
        self,
        access_token: str,
        timeout: int = 30,
        max_retries: int = 3,
        backoff_factor: float = 1.5,
        rate_limit_delay: float = 2.5,
        page_size: int = 30,
    ) -> None:
        self.page_size = page_size
        self.client = MetaAdsClient(
            access_token=access_token,
            timeout=timeout,
            max_retries=max_retries,
            backoff_factor=backoff_factor,
            rate_limit_delay=rate_limit_delay,
        )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def search(
        self,
        *,
        keyword: Optional[str] = None,
        page_url: Optional[str] = None,
        page_slug: Optional[str] = None,
        limit: int = 100,
        active_only: bool = False,
        country: str = "US",
        ad_type: str = "ALL",
    ) -> List[Ad]:
        """
        Collect up to *limit* ads and return them as a list.

        Exactly one of *keyword*, *page_url*, or *page_slug* must be provided.
        Raises :class:`ValueError` otherwise.
        """
        return list(self.iter_ads(
            keyword=keyword,
            page_url=page_url,
            page_slug=page_slug,
            limit=limit,
            active_only=active_only,
            country=country,
            ad_type=ad_type,
        ))

    def iter_ads(
        self,
        *,
        keyword: Optional[str] = None,
        page_url: Optional[str] = None,
        page_slug: Optional[str] = None,
        limit: int = 100,
        active_only: bool = False,
        country: str = "US",
        ad_type: str = "ALL",
    ) -> Iterator[Ad]:
        """
        Generator that yields :class:`Ad` objects page by page.

        Follows Graph API cursor pagination until *limit* is reached or
        results are exhausted.  Exactly one search parameter must be given.
        """
        provided = sum(x is not None for x in [keyword, page_url, page_slug])
        if provided != 1:
            raise ValueError(
                "Provide exactly one of: keyword, page_url, page_slug"
            )

        params: Dict[str, Any] = {
            "fields": AD_FIELDS,
            "ad_reached_countries": f'["{country}"]',
            "ad_active_status": "ACTIVE" if active_only else "ALL",
            "ad_type": ad_type,
        }

        if keyword:
            params["search_terms"] = keyword
            logger.info(
                "Searching by keyword: %r  (limit=%d, country=%s)",
                keyword, limit, country,
            )
        else:
            raw_input = page_url or page_slug
            slug = _extract_page_slug(raw_input)
            page_id = (
                _extract_page_id(raw_input)
                or self.client.resolve_page_id(slug)
            )
            if page_id:
                params["search_page_ids"] = f'["{page_id}"]'
                logger.info(
                    "Searching by page ID: %s  (slug=%r, limit=%d)",
                    page_id, slug, limit,
                )
            else:
                # Graceful fallback: treat slug as a keyword
                params["search_terms"] = slug
                logger.warning(
                    "Could not resolve page ID for %r — falling back to keyword search.",
                    slug,
                )

        collected = 0
        after_cursor: Optional[str] = None
        page_num = 0

        while collected < limit:
            page_num += 1
            current_params = dict(params)
            current_params["limit"] = min(self.page_size, limit - collected)
            if after_cursor:
                current_params["after"] = after_cursor

            logger.info(
                "Fetching page %d  (cursor=%s)…", page_num, after_cursor
            )

            try:
                response = self.client.get(
                    self.ADS_ARCHIVE_URL, params=current_params
                )
                data = response.json()
            except requests.exceptions.HTTPError as exc:
                status = (
                    exc.response.status_code
                    if exc.response is not None else "?"
                )
                if status == 429:
                    logger.warning("Rate-limited (429). Sleeping 30 s…")
                    time.sleep(30)
                    continue
                logger.error("HTTP %s on page %d: %s", status, page_num, exc)
                break
            except Exception as exc:
                logger.error(
                    "Unexpected error on page %d: %s", page_num, exc
                )
                break

            # Surface Graph API errors clearly
            if "error" in data:
                err = data["error"]
                logger.error(
                    "Graph API error %s: %s",
                    err.get("code"), err.get("message"),
                )
                break

            raw_ads: List[Dict] = data.get("data", [])
            if not raw_ads:
                logger.info("No more results after page %d.", page_num)
                break

            for raw in raw_ads:
                if collected >= limit:
                    return
                ad = parse_ad(raw)
                if ad:
                    yield ad
                    collected += 1

            logger.info(
                "  → %d ads collected so far  (page batch: %d)",
                collected, len(raw_ads),
            )

            # Graph API pagination
            paging = data.get("paging", {})
            after_cursor = paging.get("cursors", {}).get("after")
            if not after_cursor or not paging.get("next"):
                logger.info("Pagination complete.")
                break

        logger.info("Done. Total ads yielded: %d", collected)

    # ------------------------------------------------------------------
    # Context-manager support
    # ------------------------------------------------------------------

    def close(self) -> None:
        """Close the underlying HTTP client."""
        self.client.close()

    def __enter__(self) -> "MetaAdsScraper":
        return self

    def __exit__(self, *args) -> None:
        self.close()
