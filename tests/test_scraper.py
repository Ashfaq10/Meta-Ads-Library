"""
Tests for the Meta Ads Library Scraper.

Run with:
    python -m pytest tests/ -v
"""

import json
import pytest

from scraper.models import Ad, AdCreative, AdTargeting
from scraper.parser import parse_ad, parse_ads_response, _parse_spend_range
from scraper.browser_scraper import BrowserAdsScraper


# ---------------------------------------------------------------------------
# Shared fixture — mirrors the real Meta Graph API response shape
# ---------------------------------------------------------------------------

SAMPLE_RAW_AD: dict = {
    "ad_archive_id": "123456789",
    "page_id": "987654321",
    "page_name": "Acme Corp",
    "page_profile_uri": "https://www.facebook.com/acmecorp",
    "is_active": True,
    "ad_delivery_start_time": "2024-01-15",
    "ad_delivery_stop_time": None,
    "spend": {"lower_bound": 100, "upper_bound": 499},
    "impressions": {"lower_bound": 10000, "upper_bound": 49999},
    "currency": "USD",
    "ad_category": "NONE",
    "funding_entity": "Acme Corp",
    "ad_creative_bodies": ["Buy our amazing product today!"],
    "ad_creative_link_titles": ["Shop Now"],
    "ad_creative_link_captions": ["acme.com"],
    "ad_creative_link_button_texts": ["Learn More"],
    "ad_creative_link_urls": ["https://acme.com/shop"],
    "ad_creative_images": [{"original_image_url": "https://cdn.fb.com/img1.jpg"}],
    "ad_creative_videos": [],
    "target_ages": {"min": 25, "max": 54},
    "target_gender": ["Female", "Male"],
    "target_locations": [{"name": "United States"}, {"name": "Canada"}],
    "languages": ["en"],
    "publisher_platforms": ["facebook", "instagram"],
}


# ---------------------------------------------------------------------------
# TestAdModel
# ---------------------------------------------------------------------------

class TestAdModel:
    def test_to_dict_returns_flat_dict(self):
        ad = Ad(ad_id="1", page_name="Test Page")
        d = ad.to_dict()
        assert isinstance(d, dict)
        # Nested keys must be lifted with prefix
        assert "creative_body" in d
        assert "targeting_locations" in d
        # Original nested objects must not appear
        assert "creative" not in d
        assert "targeting" not in d

    def test_to_dict_serializes_lists(self):
        ad = Ad(publisher_platforms=["facebook", "instagram"])
        d = ad.to_dict()
        assert isinstance(d["publisher_platforms"], str)
        assert json.loads(d["publisher_platforms"]) == ["facebook", "instagram"]

    def test_creative_image_list_serialized(self):
        ad = Ad(creative=AdCreative(image_urls=["https://cdn.example.com/img.jpg"]))
        d = ad.to_dict()
        assert json.loads(d["creative_image_urls"]) == ["https://cdn.example.com/img.jpg"]


# ---------------------------------------------------------------------------
# TestParseAd
# ---------------------------------------------------------------------------

class TestParseAd:
    def test_parses_basic_fields(self):
        ad = parse_ad(SAMPLE_RAW_AD)
        assert ad is not None
        assert ad.ad_archive_id == "123456789"
        assert ad.page_id == "987654321"
        assert ad.page_name == "Acme Corp"
        assert ad.is_active is True
        assert ad.currency == "USD"

    def test_parses_spend_range(self):
        ad = parse_ad(SAMPLE_RAW_AD)
        assert ad.spend_range == "100-499"

    def test_parses_impressions_range(self):
        ad = parse_ad(SAMPLE_RAW_AD)
        assert ad.impressions_range == "10000-49999"

    def test_parses_creative(self):
        ad = parse_ad(SAMPLE_RAW_AD)
        assert ad.creative.body == "Buy our amazing product today!"
        assert ad.creative.title == "Shop Now"
        assert ad.creative.link_url == "https://acme.com/shop"
        assert "https://cdn.fb.com/img1.jpg" in ad.creative.image_urls

    def test_parses_targeting(self):
        ad = parse_ad(SAMPLE_RAW_AD)
        assert ad.targeting.age_range == "25-54"
        assert "United States" in ad.targeting.locations
        assert "Canada" in ad.targeting.locations
        assert "en" in ad.targeting.languages

    def test_parses_platforms(self):
        ad = parse_ad(SAMPLE_RAW_AD)
        assert "facebook" in ad.publisher_platforms
        assert "instagram" in ad.publisher_platforms

    def test_library_url_generated(self):
        ad = parse_ad(SAMPLE_RAW_AD)
        assert ad.library_url == "https://www.facebook.com/ads/library/?id=123456789"

    def test_returns_none_on_empty_dict(self):
        # Empty dict must return an Ad with None fields, not raise
        ad = parse_ad({})
        assert ad is not None

    def test_malformed_data_does_not_raise(self):
        bad = {"ad_creative_images": "not-a-list", "spend": "wrong"}
        try:
            ad = parse_ad(bad)
        except Exception as exc:
            pytest.fail(f"parse_ad raised unexpectedly: {exc}")


# ---------------------------------------------------------------------------
# TestParseAdsResponse
# ---------------------------------------------------------------------------

class TestParseAdsResponse:
    def test_parses_ads_key(self):
        response = {"ads": [SAMPLE_RAW_AD, SAMPLE_RAW_AD]}
        ads = parse_ads_response(response)
        assert len(ads) == 2

    def test_parses_results_key(self):
        response = {"results": [SAMPLE_RAW_AD]}
        ads = parse_ads_response(response)
        assert len(ads) == 1

    def test_returns_empty_on_empty_response(self):
        assert parse_ads_response({}) == []

    def test_skips_non_dict_entries(self):
        response = {"ads": [SAMPLE_RAW_AD, "garbage", None, 42]}
        ads = parse_ads_response(response)
        assert len(ads) == 1


# ---------------------------------------------------------------------------
# TestParseSpendRange
# ---------------------------------------------------------------------------

class TestParseSpendRange:
    def test_both_bounds(self):
        result = _parse_spend_range({"spend": {"lower_bound": 100, "upper_bound": 499}})
        assert result == "100-499"

    def test_lower_only(self):
        result = _parse_spend_range({"spend": {"lower_bound": 1000}})
        assert result == ">1000"

    def test_missing_spend(self):
        assert _parse_spend_range({}) is None


# ---------------------------------------------------------------------------
# TestBrowserAdsScraper
# ---------------------------------------------------------------------------

class TestBrowserAdsScraper:
    def test_build_url_keyword(self):
        scraper = BrowserAdsScraper()
        url = scraper._build_url(keyword="nike shoes")
        assert "q=nike+shoes" in url or "q=nike%20shoes" in url
        assert "country=US" in url

    def test_build_url_page_slug(self):
        scraper = BrowserAdsScraper()
        url = scraper._build_url(page_slug="cocacola")
        assert "q=cocacola" in url

    def test_build_url_page_url(self):
        scraper = BrowserAdsScraper()
        url = scraper._build_url(page_url="https://www.facebook.com/nike")
        assert "q=nike" in url

    def test_build_url_active_only(self):
        scraper = BrowserAdsScraper()
        url = scraper._build_url(keyword="test", active_only=True)
        assert "active_status=active" in url

    def test_build_url_country(self):
        scraper = BrowserAdsScraper()
        url = scraper._build_url(keyword="test", country="GB")
        assert "country=GB" in url

    def test_search_validates_input(self):
        scraper = BrowserAdsScraper()
        with pytest.raises(ValueError, match="exactly one"):
            scraper.search(keyword="a", page_slug="b")

    def test_search_requires_input(self):
        scraper = BrowserAdsScraper()
        with pytest.raises(ValueError, match="exactly one"):
            scraper.search()

    @pytest.mark.slow
    def test_live_browser_scrape(self):
        """
        Integration test: actually scrape the Meta Ad Library.

        Marked as 'slow' — run with:  pytest -m slow
        """
        with BrowserAdsScraper(headless=True) as scraper:
            ads = scraper.search(keyword="nike", limit=5)
            assert len(ads) > 0
            # Verify real data structure
            for ad in ads:
                assert ad.ad_archive_id is not None
                assert len(ad.ad_archive_id) > 5
                assert ad.library_url.startswith("https://www.facebook.com/ads/library/")
