#!/usr/bin/env python3
"""
Meta Ads Library Scraper — CLI

Usage examples:
  python main.py --keyword "running shoes" --limit 20 --format csv
  python main.py --page-url "https://www.facebook.com/nike" --limit 50 --format json
  python main.py --page-slug cocacola --active-only --format both
  python main.py --keyword "nike" --api --access-token YOUR_TOKEN   # API mode (token required)

Scraping modes:
  • Browser mode (default) — scrapes the public Ad Library website via Playwright.
    No token, no developer account, no verification needed.
  • API mode (--api) — uses the official Graph API with an access token.
    Requires a free token from https://developers.facebook.com/tools/explorer/
"""

import argparse
import logging
import os
import sys
from pathlib import Path

from scraper import MetaAdsScraper, BrowserAdsScraper, export_csv, export_json


def configure_logging(verbose: bool) -> None:
    """Configure root logger with a timestamped format."""
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
        datefmt="%H:%M:%S",
    )


def build_parser() -> argparse.ArgumentParser:
    """Build and return the CLI argument parser."""
    p = argparse.ArgumentParser(
        description="Scrape the Meta Ads Library (browser mode by default — no token needed)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    # ── Search mode (exactly one required) ──────────────────────────────
    mode = p.add_mutually_exclusive_group(required=True)
    mode.add_argument(
        "--keyword", "-k", metavar="TEXT",
        help="Free-text keyword search",
    )
    mode.add_argument(
        "--page-url", "-u", metavar="URL",
        help="Facebook page URL  (e.g. https://facebook.com/nike)",
    )
    mode.add_argument(
        "--page-slug", "-s", metavar="SLUG",
        help="Facebook page slug  (e.g. nike)",
    )

    # ── Filters ─────────────────────────────────────────────────────────
    p.add_argument(
        "--limit", "-n", type=int, default=20,
        help="Maximum ads to collect  (default: 20)",
    )
    p.add_argument(
        "--active-only", action="store_true",
        help="Return only currently active ads",
    )
    p.add_argument(
        "--country", default="US",
        help="ISO-3166 2-letter country code  (default: US)",
    )
    p.add_argument(
        "--ad-type", default="all",
        choices=["all", "political_and_issue_ads"],
        help="Ad category filter  (default: all)",
    )

    # ── Output ───────────────────────────────────────────────────────────
    p.add_argument(
        "--output-dir", "-o", default="output",
        help="Output directory  (default: ./output)",
    )
    p.add_argument(
        "--output-name", default="ads",
        help="Base filename without extension  (default: ads)",
    )
    p.add_argument(
        "--format", "-f", default="json",
        choices=["csv", "json", "both"],
        help="Export format  (default: json)",
    )

    # ── Scraping mode ────────────────────────────────────────────────────
    p.add_argument(
        "--api", action="store_true",
        help="Use the Graph API instead of browser scraping (requires --access-token)",
    )
    p.add_argument(
        "--access-token", "-t", metavar="TOKEN",
        default=os.environ.get("META_ACCESS_TOKEN"),
        help=(
            "Meta Graph API access token (only needed with --api). "
            "Get one free at https://developers.facebook.com/tools/explorer/ "
            "(or set META_ACCESS_TOKEN env var)"
        ),
    )

    # ── Browser options ──────────────────────────────────────────────────
    p.add_argument(
        "--headed", action="store_true",
        help="Run browser in headed mode (visible window) — useful for debugging",
    )

    # ── Misc ─────────────────────────────────────────────────────────────
    p.add_argument(
        "--verbose", "-v", action="store_true",
        help="Enable debug logging",
    )
    p.add_argument(
        "--rate-delay", type=float, default=2.5,
        help="Seconds between API requests  (default: 2.5, API mode only)",
    )
    p.add_argument(
        "--retries", type=int, default=3,
        help="Max retries on failure  (default: 3, API mode only)",
    )

    return p


def main() -> None:
    """Parse arguments, run the scraper, and export results."""
    parser = build_parser()
    args = parser.parse_args()
    configure_logging(args.verbose)

    logger = logging.getLogger("main")

    if args.api:
        # ── Graph API mode ──────────────────────────────────────────
        if not args.access_token:
            parser.error(
                "Access token required for API mode.\n"
                "  Option 1: --access-token YOUR_TOKEN\n"
                "  Option 2: set META_ACCESS_TOKEN=YOUR_TOKEN in your environment\n"
                "  Option 3: drop --api to use browser scraping (no token needed)\n"
                "  Get a token at: https://developers.facebook.com/tools/explorer/"
            )

        logger.info("Using Graph API mode (access token provided).")
        with MetaAdsScraper(
            access_token=args.access_token,
            rate_limit_delay=args.rate_delay,
            max_retries=args.retries,
        ) as scraper:
            ads = scraper.search(
                keyword=args.keyword,
                page_url=args.page_url,
                page_slug=args.page_slug,
                limit=args.limit,
                active_only=args.active_only,
                country=args.country,
                ad_type=args.ad_type.upper(),
            )
    else:
        # ── Browser scraping mode (default) ─────────────────────────
        logger.info(
            "Using browser scraping mode — no API token required.\n"
            "            (Add --api --access-token TOKEN to use the Graph API instead)"
        )
        with BrowserAdsScraper(headless=not args.headed) as scraper:
            ads = scraper.search(
                keyword=args.keyword,
                page_url=args.page_url,
                page_slug=args.page_slug,
                limit=args.limit,
                active_only=args.active_only,
                country=args.country,
                ad_type=args.ad_type,
            )

    if not ads:
        logger.warning("No ads found. Try a different search term or check your connection.")
        sys.exit(0)

    logger.info("Collected %d ads.", len(ads))

    base = Path(args.output_dir) / args.output_name

    if args.format in ("json", "both"):
        export_json(ads, str(base.with_suffix(".json")))

    if args.format in ("csv", "both"):
        export_csv(ads, str(base.with_suffix(".csv")))

    logger.info("Done ✓")


if __name__ == "__main__":
    main()
