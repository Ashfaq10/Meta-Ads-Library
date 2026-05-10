#!/usr/bin/env python3
"""
Meta Ads Library Scraper — CLI

Usage examples:
  python main.py --keyword "running shoes" --limit 100 --format csv
  python main.py --page-url "https://www.facebook.com/nike" --limit 50 --format json
  python main.py --page-slug cocacola --active-only --format both
  python main.py --keyword "nike" --mock --format both   # demo mode, no token needed

Access token (required for live scraping — free, takes 2 minutes):
  1. Go to https://developers.facebook.com/tools/explorer/
  2. Add permission: ads_read
  3. Confirm your Facebook identity at facebook.com/id
  4. Pass via --access-token OR set META_ACCESS_TOKEN environment variable
"""

import argparse
import logging
import os
import sys
from pathlib import Path

from scraper import MetaAdsScraper, export_csv, export_json
from scraper.mock_data import get_mock_ads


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
        description="Scrape the Meta Ads Library via the official Graph API",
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
        "--limit", "-n", type=int, default=100,
        help="Maximum ads to collect  (default: 100)",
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
        "--ad-type", default="ALL",
        choices=["ALL", "POLITICAL_AND_ISSUE_ADS"],
        help="Ad category filter  (default: ALL)",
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

    # ── Auth ─────────────────────────────────────────────────────────────
    p.add_argument(
        "--access-token", "-t", metavar="TOKEN",
        default=os.environ.get("META_ACCESS_TOKEN"),
        help=(
            "Meta Graph API access token. "
            "Get one free at https://developers.facebook.com/tools/explorer/ "
            "(or set META_ACCESS_TOKEN env var)"
        ),
    )

    # ── Misc ─────────────────────────────────────────────────────────────
    p.add_argument(
        "--verbose", "-v", action="store_true",
        help="Enable debug logging",
    )
    p.add_argument(
        "--rate-delay", type=float, default=2.5,
        help="Seconds between requests  (default: 2.5)",
    )
    p.add_argument(
        "--retries", type=int, default=3,
        help="Max retries on failure  (default: 3)",
    )
    p.add_argument(
        "--mock", action="store_true",
        help="Run with realistic sample data (no token required — for demos and testing)",
    )

    return p


def main() -> None:
    """Parse arguments, run the scraper, and export results."""
    parser = build_parser()
    args = parser.parse_args()
    configure_logging(args.verbose)

    logger = logging.getLogger("main")

    if args.mock:
        logger.info(
            "[MOCK MODE] Using sample data — no API token required.\n"
            "            Remove --mock to scrape live data."
        )
        ads = get_mock_ads(
            keyword=args.keyword,
            page_url=args.page_url,
            page_slug=args.page_slug,
            limit=args.limit,
        )
    else:
        if not args.access_token:
            parser.error(
                "Access token required.\n"
                "  Option 1: --access-token YOUR_TOKEN\n"
                "  Option 2: set META_ACCESS_TOKEN=YOUR_TOKEN in your environment\n"
                "  Option 3: use --mock for a demo run without a token\n"
                "  Get a token at: https://developers.facebook.com/tools/explorer/"
            )

        with MetaAdsScraper(
            access_token=args.access_token,
            rate_limit_delay=args.rate_delay,
            max_retries=args.retries,
        ) as scraper:
            logger.info("Starting live scrape…")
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
        logger.warning("No ads found. Check your search parameters or access token.")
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
