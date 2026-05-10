"""
Meta Ads Library Scraper — Mock Data

Provides realistic sample Ad objects for local testing and demo purposes
when the live API is unavailable (e.g. pending identity verification).

Enable with:  python main.py --keyword "nike" --mock --format both
              python main.py --page-slug cocacola --mock --format json
"""

from typing import List
from .models import Ad, AdCreative, AdTargeting


# ---------------------------------------------------------------------------
# Brand-specific mock ad pools
# ---------------------------------------------------------------------------

_NIKE_ADS: List[Ad] = [
    Ad(
        ad_id="ad_001", ad_archive_id="123456789001",
        page_id="111111111", page_name="Nike",
        page_url="https://www.facebook.com/nike",
        is_active=True, start_date="2024-03-01", end_date=None,
        spend_range="1000-4999", impressions_range="100000-499999",
        currency="USD", ad_category="NONE", funding_entity="Nike, Inc.",
        creative=AdCreative(
            body="Just Do It. Shop the latest Nike running shoes.",
            title="Nike Running 2024", caption="nike.com", cta_text="Shop Now",
            link_url="https://www.nike.com/running",
            image_urls=["https://cdn.example.com/nike_run.jpg"], video_urls=[],
        ),
        targeting=AdTargeting(age_range="18-34", genders="All",
                              locations=["United States", "Canada"], languages=["en"]),
        publisher_platforms=["facebook", "instagram"],
        library_url="https://www.facebook.com/ads/library/?id=123456789001",
    ),
    Ad(
        ad_id="ad_002", ad_archive_id="123456789002",
        page_id="111111111", page_name="Nike",
        page_url="https://www.facebook.com/nike",
        is_active=True, start_date="2024-03-15", end_date=None,
        spend_range="500-999", impressions_range="50000-99999",
        currency="USD", ad_category="NONE", funding_entity="Nike, Inc.",
        creative=AdCreative(
            body="New season, new gear. Explore Nike Basketball.",
            title="Nike Basketball Collection", caption="nike.com", cta_text="Learn More",
            link_url="https://www.nike.com/basketball",
            image_urls=["https://cdn.example.com/nike_bball.jpg"], video_urls=[],
        ),
        targeting=AdTargeting(age_range="18-44", genders="Male",
                              locations=["United States"], languages=["en"]),
        publisher_platforms=["facebook", "instagram", "messenger"],
        library_url="https://www.facebook.com/ads/library/?id=123456789002",
    ),
    Ad(
        ad_id="ad_003", ad_archive_id="123456789003",
        page_id="111111111", page_name="Nike",
        page_url="https://www.facebook.com/nike",
        is_active=False, start_date="2024-01-05", end_date="2024-02-01",
        spend_range="100-499", impressions_range="10000-49999",
        currency="USD", ad_category="NONE", funding_entity="Nike, Inc.",
        creative=AdCreative(
            body="The Nike Air Max 90 — an icon reimagined.",
            title="Nike Air Max 90", caption="nike.com", cta_text="Buy Now",
            link_url="https://www.nike.com/airmax",
            image_urls=["https://cdn.example.com/nike_am90.jpg"], video_urls=[],
        ),
        targeting=AdTargeting(age_range="18-54", genders="All",
                              locations=["United States", "United Kingdom"], languages=["en"]),
        publisher_platforms=["facebook"],
        library_url="https://www.facebook.com/ads/library/?id=123456789003",
    ),
]

_COCACOLA_ADS: List[Ad] = [
    Ad(
        ad_id="ad_cc_001", ad_archive_id="987654321001",
        page_id="555555555", page_name="Coca-Cola",
        page_url="https://www.facebook.com/cocacola",
        is_active=True, start_date="2024-02-14", end_date=None,
        spend_range="5000-9999", impressions_range="500000-999999",
        currency="USD", ad_category="NONE", funding_entity="The Coca-Cola Company",
        creative=AdCreative(
            body="Open Happiness. Share a Coke with someone special.",
            title="Share a Coke — Spring 2024", caption="coca-cola.com",
            cta_text="Learn More", link_url="https://www.coca-cola.com/share-a-coke",
            image_urls=["https://cdn.example.com/coke_share.jpg"], video_urls=[],
        ),
        targeting=AdTargeting(age_range="13-45", genders="All",
                              locations=["United States", "Canada", "Mexico"], languages=["en", "es"]),
        publisher_platforms=["facebook", "instagram"],
        library_url="https://www.facebook.com/ads/library/?id=987654321001",
    ),
    Ad(
        ad_id="ad_cc_002", ad_archive_id="987654321002",
        page_id="555555555", page_name="Coca-Cola",
        page_url="https://www.facebook.com/cocacola",
        is_active=True, start_date="2024-03-01", end_date=None,
        spend_range="10000-49999", impressions_range="1000000-4999999",
        currency="USD", ad_category="NONE", funding_entity="The Coca-Cola Company",
        creative=AdCreative(
            body="Taste the feeling. New Coca-Cola Zero Sugar — all the taste, zero sugar.",
            title="Coca-Cola Zero Sugar", caption="coca-cola.com",
            cta_text="Try Now", link_url="https://www.coca-cola.com/zero-sugar",
            image_urls=["https://cdn.example.com/coke_zero.jpg"],
            video_urls=["https://cdn.example.com/coke_zero_ad.mp4"],
        ),
        targeting=AdTargeting(age_range="18-49", genders="All",
                              locations=["United States"], languages=["en"]),
        publisher_platforms=["facebook", "instagram", "audience_network"],
        library_url="https://www.facebook.com/ads/library/?id=987654321002",
    ),
    Ad(
        ad_id="ad_cc_003", ad_archive_id="987654321003",
        page_id="555555555", page_name="Coca-Cola",
        page_url="https://www.facebook.com/cocacola",
        is_active=False, start_date="2023-12-01", end_date="2024-01-15",
        spend_range="1000-4999", impressions_range="100000-499999",
        currency="USD", ad_category="NONE", funding_entity="The Coca-Cola Company",
        creative=AdCreative(
            body="Holiday magic in every sip. Coca-Cola — the official taste of the season.",
            title="Holiday with Coca-Cola", caption="coca-cola.com",
            cta_text="Shop Gifts", link_url="https://www.coca-cola.com/holiday",
            image_urls=["https://cdn.example.com/coke_holiday.jpg"], video_urls=[],
        ),
        targeting=AdTargeting(age_range="18-65+", genders="All",
                              locations=["United States", "Canada", "United Kingdom"], languages=["en"]),
        publisher_platforms=["facebook"],
        library_url="https://www.facebook.com/ads/library/?id=987654321003",
    ),
]

_ADIDAS_ADS: List[Ad] = [
    Ad(
        ad_id="ad_adi_001", ad_archive_id="111122223001",
        page_id="222222222", page_name="Adidas",
        page_url="https://www.facebook.com/adidas",
        is_active=True, start_date="2024-02-20", end_date=None,
        spend_range="5000-9999", impressions_range="500000-999999",
        currency="USD", ad_category="NONE", funding_entity="Adidas AG",
        creative=AdCreative(
            body="Impossible is Nothing. Shop Adidas Originals.",
            title="Adidas Originals Spring Collection", caption="adidas.com",
            cta_text="Shop Now", link_url="https://www.adidas.com/originals",
            image_urls=["https://cdn.example.com/adidas_orig.jpg"], video_urls=[],
        ),
        targeting=AdTargeting(age_range="16-34", genders="All",
                              locations=["United States", "United Kingdom", "Germany"], languages=["en"]),
        publisher_platforms=["facebook", "instagram"],
        library_url="https://www.facebook.com/ads/library/?id=111122223001",
    ),
]

# Generic / fallback ads shown for unknown keywords
_GENERIC_ADS: List[Ad] = [
    Ad(
        ad_id="ad_gen_001", ad_archive_id="999999990001",
        page_id="666666666", page_name="Puma",
        page_url="https://www.facebook.com/puma",
        is_active=False, start_date="2024-01-10", end_date="2024-02-28",
        spend_range="100-499", impressions_range="10000-49999",
        currency="USD", ad_category="NONE", funding_entity="PUMA SE",
        creative=AdCreative(
            body="Speed meets style. New Puma Nitro collection now live.",
            title="Puma Nitro — Run Faster", caption="puma.com",
            cta_text="Buy Now", link_url="https://www.puma.com/nitro",
            image_urls=["https://cdn.example.com/puma_nitro.jpg"],
            video_urls=["https://cdn.example.com/puma_nitro.mp4"],
        ),
        targeting=AdTargeting(age_range="18-40", genders="All",
                              locations=["United States"], languages=["en"]),
        publisher_platforms=["facebook"],
        library_url="https://www.facebook.com/ads/library/?id=999999990001",
    ),
    Ad(
        ad_id="ad_gen_002", ad_archive_id="999999990002",
        page_id="777777777", page_name="Under Armour",
        page_url="https://www.facebook.com/underarmour",
        is_active=True, start_date="2024-03-05", end_date=None,
        spend_range="1000-4999", impressions_range="100000-499999",
        currency="USD", ad_category="NONE", funding_entity="Under Armour, Inc.",
        creative=AdCreative(
            body="Protect This House. Under Armour Training Gear.",
            title="UA Training 2024", caption="underarmour.com",
            cta_text="Shop Now", link_url="https://www.underarmour.com/training",
            image_urls=["https://cdn.example.com/ua_train.jpg"], video_urls=[],
        ),
        targeting=AdTargeting(age_range="18-45", genders="All",
                              locations=["United States", "Canada", "Australia"], languages=["en"]),
        publisher_platforms=["facebook", "instagram"],
        library_url="https://www.facebook.com/ads/library/?id=999999990002",
    ),
]

# Lookup table: keyword/slug → relevant ads
_MOCK_INDEX = {
    "nike": _NIKE_ADS,
    "cocacola": _COCACOLA_ADS,
    "coca-cola": _COCACOLA_ADS,
    "coca_cola": _COCACOLA_ADS,
    "coke": _COCACOLA_ADS,
    "adidas": _ADIDAS_ADS,
    "puma": [_GENERIC_ADS[0]],
    "under armour": [_GENERIC_ADS[1]],
    "underarmour": [_GENERIC_ADS[1]],
}

# All ads combined — returned when no match found
MOCK_ADS: List[Ad] = _NIKE_ADS + _COCACOLA_ADS + _ADIDAS_ADS + _GENERIC_ADS


def get_mock_ads(
    keyword: str = None,
    page_url: str = None,
    page_slug: str = None,
    limit: int = 100,
) -> List[Ad]:
    """
    Return relevant mock ads for the given search term.

    Looks up the keyword or slug in the mock index; falls back to all
    mock ads if no specific match is found.
    """
    term = (keyword or page_slug or page_url or "").lower().strip()

    # Remove facebook.com prefix from URLs
    if "facebook.com/" in term:
        term = term.split("facebook.com/")[-1].rstrip("/")

    ads = _MOCK_INDEX.get(term, MOCK_ADS)
    return ads[:limit]
