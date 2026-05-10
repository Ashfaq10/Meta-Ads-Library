"""
Meta Ads Library Scraper — HTTP Client

Uses the official Meta Graph API (ads_archive endpoint).
No cookies or browser session required — only a free access token.

Get a token in 2 minutes:
  1. Go to https://developers.facebook.com/tools/explorer/
  2. Click "Generate Access Token"
  3. Copy the token

Wraps requests.Session with:
  • urllib3.Retry  (max_retries=3, backoff_factor=1.5, status_forcelist=[429,500,502,503,504])
  • Rate limiter   (minimum delay between requests, default 2.5 s)
  • 429 handling   (additional 30 s sleep before next attempt)
  • Browser-like User-Agent header
"""

import logging
import time
from typing import Any, Dict, Optional

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

logger = logging.getLogger(__name__)

GRAPH_API_VERSION = "v19.0"
GRAPH_API_BASE = f"https://graph.facebook.com/{GRAPH_API_VERSION}"


class MetaAdsClient:
    """
    HTTP client for the Meta Graph API Ads Archive endpoint.

    Handles retries, rate limiting, 429 back-off, and injects the
    access token into every request automatically.

    Usage::

        with MetaAdsClient(access_token="YOUR_TOKEN") as client:
            response = client.get(url, params={...})
    """

    HEADERS: Dict[str, str] = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        ),
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "gzip, deflate, br",
        "Referer": "https://www.facebook.com/ads/library/",
        "Origin": "https://www.facebook.com",
        "Sec-Fetch-Dest": "empty",
        "Sec-Fetch-Mode": "cors",
        "Sec-Fetch-Site": "same-origin",
    }

    def __init__(
        self,
        access_token: str,
        timeout: int = 30,
        max_retries: int = 3,
        backoff_factor: float = 1.5,
        rate_limit_delay: float = 2.5,
    ) -> None:
        if not access_token:
            raise ValueError(
                "access_token is required.\n"
                "Get a free token at: https://developers.facebook.com/tools/explorer/"
            )
        self.access_token = access_token
        self.timeout = timeout
        self.rate_limit_delay = rate_limit_delay
        self._last_request_time: float = 0.0
        self.session = self._build_session(max_retries, backoff_factor)

    def _build_session(self, max_retries: int, backoff_factor: float) -> requests.Session:
        """Create a Session with retry logic on both http:// and https://."""
        session = requests.Session()
        session.headers.update(self.HEADERS)
        retry_strategy = Retry(
            total=max_retries,
            backoff_factor=backoff_factor,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET", "POST"],
            raise_on_status=False,
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("https://", adapter)
        session.mount("http://", adapter)
        return session

    def _rate_limit(self) -> None:
        """Block until the minimum inter-request delay has elapsed."""
        elapsed = time.time() - self._last_request_time
        if elapsed < self.rate_limit_delay:
            time.sleep(self.rate_limit_delay - elapsed)
        self._last_request_time = time.time()

    def get(self, url: str, params: Optional[Dict[str, Any]] = None) -> requests.Response:
        """Issue a rate-limited GET, inject the access token, and return the response."""
        self._rate_limit()
        params = dict(params or {})
        params["access_token"] = self.access_token
        safe_params = {k: v for k, v in params.items() if k != "access_token"}
        logger.debug("GET %s  params=%s", url, safe_params)
        response = self.session.get(url, params=params, timeout=self.timeout)
        if response.status_code == 429:
            logger.warning("429 received — sleeping 30 s before retry.")
            time.sleep(30)
            response = self.session.get(url, params=params, timeout=self.timeout)
        if not response.ok:
            # Always log Meta's actual error body — this is the key diagnostic info
            try:
                err = response.json()
                logger.error(
                    "Meta API error %s: %s (type=%s, code=%s, fbtrace=%s)",
                    response.status_code,
                    err.get("error", {}).get("message", response.text[:300]),
                    err.get("error", {}).get("type"),
                    err.get("error", {}).get("code"),
                    err.get("error", {}).get("fbtrace_id"),
                )
            except Exception:
                logger.error("HTTP %s — body: %s", response.status_code, response.text[:300])
        response.raise_for_status()
        return response


    def post(self, url: str, data: Optional[Dict[str, Any]] = None) -> requests.Response:
        """Issue a rate-limited POST and return the response."""
        self._rate_limit()
        data = dict(data or {})
        data["access_token"] = self.access_token
        logger.debug("POST %s", url)
        response = self.session.post(url, data=data, timeout=self.timeout)
        response.raise_for_status()
        return response

    def resolve_page_id(self, slug: str) -> Optional[str]:
        """
        Resolve a Facebook page slug to its numeric page ID via the Graph API.

        Returns the page ID string, or None if the slug cannot be resolved.
        """
        try:
            url = f"{GRAPH_API_BASE}/{slug}"
            data = self.get(url, params={"fields": "id,name"}).json()
            page_id = data.get("id")
            if page_id:
                logger.debug(
                    "Resolved slug %r → page_id=%s  name=%r",
                    slug, page_id, data.get("name"),
                )
            return page_id
        except Exception as exc:
            logger.warning("Could not resolve page slug %r: %s", slug, exc)
            return None

    def close(self) -> None:
        """Close the underlying requests Session."""
        self.session.close()

    def __enter__(self) -> "MetaAdsClient":
        return self

    def __exit__(self, *args) -> None:
        self.close()
