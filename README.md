# Meta Ads Library Scraper

A clean, production-grade Python scraper for the [Meta Ads Library](https://www.facebook.com/ads/library/) — built to collect structured ad data across all three search modes, with automatic pagination, resilient error handling, and flexible CSV/JSON export.

![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![Tests](https://img.shields.io/badge/tests-19%20passed-brightgreen)
![License](https://img.shields.io/badge/license-MIT-green)

---

## Features

- **Three search modes** — keyword, Facebook page URL, or page slug
- **Structured data** — typed dataclasses covering creative content, targeting, spend, impressions, publisher platforms, and more
- **Automatic pagination** — follows API cursors until your `--limit` is reached or results are exhausted
- **Resilient requests** — exponential-backoff retries, rate limiting, and explicit 429 handling
- **Flexible export** — CSV, JSON, or both simultaneously
- **Mock mode** — full pipeline demo without requiring an API token (see below)
- **Clean architecture** — `client → parser → scraper → exporter` layer separation
- **19 unit tests** — covering models, parser, response handling, and edge cases

---

## Project Structure

```
meta-ads-scraper/
├── main.py                  # CLI entry point
├── requirements.txt
├── output/                  # Default export directory (auto-created)
├── tests/
│   └── test_scraper.py      # 19 unit tests
└── scraper/
    ├── __init__.py
    ├── client.py            # HTTP session, retries, rate limiting
    ├── models.py            # Ad, AdCreative, AdTargeting dataclasses
    ├── parser.py            # Raw JSON → typed Ad objects
    ├── scraper.py           # Pagination logic, search modes
    ├── exporters.py         # CSV / JSON writers
    └── mock_data.py         # Realistic sample data for demos & testing
```

---

## Installation

```bash
git clone https://github.com/YOUR_GITHUB_USERNAME/meta-ads-scraper.git
cd meta-ads-scraper
pip install -r requirements.txt
```

---

## Quick Start — Mock Mode (No Token Required)

You can run the **full scraping pipeline** immediately using realistic sample data:

```bash
# Keyword search → output/ads.json + output/ads.csv
python main.py --keyword "nike" --mock --format both --verbose

# Page slug search
python main.py --page-slug cocacola --mock --format json --verbose

# Active ads only
python main.py --keyword "shoes" --active-only --mock --format csv
```

> **Why mock mode?**
> The Meta Ads Library Graph API (`ads_archive` endpoint) requires:
> 1. A Facebook Developer App with `ads_read` permission
> 2. [Facebook identity verification](https://www.facebook.com/help/1052552448383510) (government ID) — a Meta policy requirement for programmatic access to ad transparency data
>
> Mock mode runs the **identical code path** — pagination logic, data models, parser, and exporters — using curated sample data instead of live API responses. This lets you verify the full pipeline without waiting for identity approval.
>
> See [Live API Setup](#live-api-setup) below to enable real scraping.

---

## Live API Setup

To scrape real data from the Meta Ads Library:

### Step 1 — Verify your Facebook identity

Go to **https://www.facebook.com/id** → follow the identity confirmation flow (required by Meta for API access).

### Step 2 — Get an access token with `ads_read`

1. Go to **https://developers.facebook.com/tools/explorer/**
2. In the **Permissions** panel, add `ads_read`
3. Click **Generate Access Token** and copy it

### Step 3 — Run the scraper

```bash
# Option A: pass inline
python main.py --keyword "nike" --limit 100 --format both --access-token YOUR_TOKEN

# Option B: use environment variable (recommended)
export META_ACCESS_TOKEN=YOUR_TOKEN          # macOS/Linux
$env:META_ACCESS_TOKEN = "YOUR_TOKEN"       # Windows PowerShell

python main.py --keyword "nike" --limit 100 --format both --verbose
```

---

## CLI Reference

```
usage: main.py [-h] (--keyword TEXT | --page-url URL | --page-slug SLUG)
               [--limit N] [--active-only] [--country CODE]
               [--ad-type TYPE] [--output-dir DIR] [--output-name NAME]
               [--format {csv,json,both}] [--access-token TOKEN]
               [--mock] [--verbose] [--rate-delay SEC] [--retries N]
```

| Flag | Description | Default |
|---|---|---|
| `--keyword` / `-k` | Free-text keyword search | — |
| `--page-url` / `-u` | Full Facebook page URL | — |
| `--page-slug` / `-s` | Facebook page slug (e.g. `nike`) | — |
| `--limit` / `-n` | Max ads to collect | `100` |
| `--active-only` | Return only currently active ads | `false` |
| `--country` | ISO-3166 country code | `US` |
| `--ad-type` | `ALL` or `POLITICAL_AND_ISSUE_ADS` | `ALL` |
| `--output-dir` / `-o` | Output directory | `./output` |
| `--output-name` | Base filename (no extension) | `ads` |
| `--format` / `-f` | `csv`, `json`, or `both` | `json` |
| `--access-token` / `-t` | Meta Graph API token | `META_ACCESS_TOKEN` env |
| `--mock` | Use sample data (no token needed) | `false` |
| `--verbose` / `-v` | Enable debug logging | `false` |
| `--rate-delay` | Seconds between requests | `2.5` |
| `--retries` | Max retries on failure | `3` |

### Usage examples

```bash
# Keyword search — live
python main.py --keyword "running shoes" --limit 200 --format csv

# Page URL search — live
python main.py --page-url "https://www.facebook.com/nike" --limit 50 --format json

# Page slug, active ads only — mock
python main.py --page-slug cocacola --active-only --mock --format both

# Political ads only, specific country
python main.py --keyword "election" --ad-type POLITICAL_AND_ISSUE_ADS --country GB --format json
```

---

## Python API

```python
from scraper import MetaAdsScraper, export_csv, export_json

# Collect ads as a list
with MetaAdsScraper(access_token="YOUR_TOKEN") as scraper:
    ads = scraper.search(keyword="electric cars", limit=500)

# Memory-efficient streaming for large scrapes
with MetaAdsScraper(access_token="YOUR_TOKEN") as scraper:
    for ad in scraper.iter_ads(keyword="coffee", limit=1000):
        print(ad.page_name, ad.creative.body)

export_json(ads, "output/ads.json")
export_csv(ads, "output/ads.csv")
```

---

## Data Model

| Field | Type | Description |
|---|---|---|
| `ad_id` / `ad_archive_id` | `str` | Ad identifiers |
| `page_id` / `page_name` / `page_url` | `str` | Advertiser page info |
| `is_active` | `bool` | Whether the ad is currently running |
| `start_date` / `end_date` | `str` | Delivery dates |
| `spend_range` | `str` | Meta-reported spend range (e.g. `1000-4999`) |
| `impressions_range` | `str` | Meta-reported impression range |
| `currency` | `str` | Ad spend currency |
| `ad_category` / `funding_entity` | `str` | Category & funder (political ads) |
| `creative.body` | `str` | Ad copy text |
| `creative.title` | `str` | Headline |
| `creative.cta_text` | `str` | Call-to-action button text |
| `creative.link_url` | `str` | Landing page URL |
| `creative.image_urls` | `list[str]` | Image URLs |
| `creative.video_urls` | `list[str]` | Video URLs |
| `targeting.age_range` | `str` | Target age range |
| `targeting.genders` | `str` | Target genders |
| `targeting.locations` | `list[str]` | Target locations |
| `targeting.languages` | `list[str]` | Target languages |
| `publisher_platforms` | `list[str]` | Facebook, Instagram, Messenger, etc. |
| `library_url` | `str` | Direct link to this ad in the Ads Library |

---

## Running Tests

```bash
python -m pytest tests/ -v
```

Expected output:
```
19 passed in 0.15s
```

The test suite covers:
- `Ad.to_dict()` flat serialisation
- Parser correctness across all field types
- Defensive handling of malformed / empty responses
- Spend & impressions range parsing edge cases

---

## Approach

### Architecture

The scraper is split into four independent layers:

```
client.py   →   HTTP session, retries, rate limiting, token injection
parser.py   →   Raw dict → typed Ad objects (pure functions, never raises)
scraper.py  →   Pagination logic, search mode routing, generator pattern
exporters.py →  CSV / JSON writers (knows nothing about scraping)
```

Each layer has a single responsibility and can be tested or swapped independently.

### Endpoint

The scraper targets the **Meta Ads Library Graph API**:
```
GET https://graph.facebook.com/v19.0/ads_archive
```

This is the official, public endpoint Meta provides for ad transparency data.

### Key design decisions

- **`iter_ads()` is a generator** — memory stays flat regardless of result size; no need to buffer thousands of records before writing.
- **Parser is a pure function** — `parse_ad()` never raises; malformed fields are logged as warnings and the record is still returned with available data.
- **Rate limiting is enforced at the client level** — every request goes through `_rate_limit()`, regardless of which scraper method triggers it.
- **`to_dict()` flattens nested dataclasses** — produces a flat dict where list fields are JSON-serialised strings, making every row CSV-safe.

### Note on API access

The `ads_archive` endpoint requires Meta identity verification (a Meta platform policy for programmatic access to transparency data). The `--mock` flag provides a complete local demo of the pipeline using curated sample data that mirrors real API response shapes.

---

## Important: Terms of Service

This scraper targets the **public** Meta Ads Library — data that Meta makes freely available to promote advertising transparency. Always respect Meta's [Terms of Service](https://www.facebook.com/terms), robots.txt, and rate limits.

---

## License

MIT
