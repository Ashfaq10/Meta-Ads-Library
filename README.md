# Meta Ads Library Scraper

A professional scraper for the [Meta Ad Library](https://www.facebook.com/ads/library/) that collects ad data and exports it to **CSV** and **JSON** formats.

## Features

- **Two scraping modes:**
  - **Browser mode (default)** — scrapes the public Ad Library website via Playwright. No API token, no developer account, no identity verification needed.
  - **API mode** — uses the official Meta Graph API (`ads_archive` endpoint) for structured data with spend, impressions, and targeting details.
- **Keyword & page search** — search by keyword, Facebook page URL, or page slug.
- **Pagination handling** — automatic scrolling (browser) or cursor-based pagination (API).
- **Multi-format export** — CSV, JSON, or both.
- **Rate limiting & retries** — built-in backoff, 429 handling, and configurable delays.
- **Clean data models** — typed dataclasses with flat-dict export for easy analysis.

## Quick Start

### 1. Install dependencies

```bash
pip install -r requirements.txt
playwright install chromium
```

### 2. Run a scrape (no token needed!)

```bash
# Search by keyword — scrapes real ads from the public Ad Library
python main.py --keyword "nike" --limit 20 --format both

# Search by page slug
python main.py --page-slug cocacola --limit 15 --format json

# Search by page URL
python main.py --page-url "https://www.facebook.com/nike" --format csv

# Active ads only, specific country
python main.py --keyword "adidas" --active-only --country GB --limit 30
```

### 3. Check results

Output files are saved to `./output/` by default:
- `output/ads.json` — structured JSON array
- `output/ads.csv` — flat CSV with all fields

## CLI Options

| Option | Description | Default |
|--------|-------------|---------|
| `--keyword, -k` | Free-text keyword search | — |
| `--page-url, -u` | Facebook page URL | — |
| `--page-slug, -s` | Facebook page slug (e.g. `nike`) | — |
| `--limit, -n` | Maximum ads to collect | `20` |
| `--active-only` | Only currently active ads | `False` |
| `--country` | ISO 3166 country code | `US` |
| `--format, -f` | Export format: `csv`, `json`, `both` | `json` |
| `--output-dir, -o` | Output directory | `./output` |
| `--output-name` | Base filename (without extension) | `ads` |
| `--headed` | Show browser window (for debugging) | `False` |
| `--verbose, -v` | Debug logging | `False` |
| `--api` | Use Graph API instead of browser | `False` |
| `--access-token, -t` | Meta Graph API token (API mode only) | `$META_ACCESS_TOKEN` |

## API Mode (Optional)

If you have a Meta Graph API access token, you can use the structured API endpoint for richer data (spend ranges, impressions, targeting):

```bash
python main.py --keyword "nike" --api --access-token YOUR_TOKEN --limit 100 --format both
```

Get a free token at: [Graph API Explorer](https://developers.facebook.com/tools/explorer/)

## Architecture

```
meta-ads-scraper/
├── main.py                    # CLI entry point
├── scraper/
│   ├── __init__.py            # Public package interface
│   ├── browser_scraper.py     # Playwright-based scraper (default, no token)
│   ├── scraper.py             # Graph API scraper (token required)
│   ├── client.py              # HTTP client with retries & rate limiting
│   ├── parser.py              # API response → Ad object parser
│   ├── models.py              # Ad, AdCreative, AdTargeting dataclasses
│   └── exporters.py           # CSV & JSON export functions
├── tests/
│   └── test_scraper.py        # Unit & integration tests (26 tests)
├── output/                    # Generated output files
├── requirements.txt
└── pyproject.toml
```

## Data Model

Each scraped ad is represented as an `Ad` dataclass with the following fields:

| Field | Browser Mode | API Mode |
|-------|:---:|:---:|
| `ad_archive_id` | ✅ | ✅ |
| `page_name` | ✅ | ✅ |
| `page_url` | ✅ | ✅ |
| `is_active` | ✅ | ✅ |
| `creative_body` | ✅ | ✅ |
| `creative_cta_text` | ✅ | ✅ |
| `creative_image_urls` | ✅ | ✅ |
| `publisher_platforms` | ✅ | ✅ |
| `library_url` | ✅ | ✅ |
| `start_date` | ✅ | ✅ |
| `spend_range` | ❌ | ✅ |
| `impressions_range` | ❌ | ✅ |
| `targeting` (age, gender, location) | ❌ | ✅ |
| `currency` | ❌ | ✅ |

## Testing

```bash
# Run unit tests (fast, no network)
python -m pytest tests/ -v -m "not slow"

# Run all tests including live browser scrape
python -m pytest tests/ -v
```

## Requirements

- Python 3.9+
- `requests` — HTTP client (API mode)
- `playwright` — browser automation (browser mode)
- `pytest` — testing

## License

MIT
