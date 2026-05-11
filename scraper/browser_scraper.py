"""
Meta Ads Library Scraper — Browser-Based Scraper (Playwright)

Scrapes the publicly accessible Meta Ad Library website directly:
    https://www.facebook.com/ads/library/

NO access token required. NO developer verification needed.
Uses Playwright to render the page and extract ad data from the DOM.

Usage::

    from scraper.browser_scraper import BrowserAdsScraper

    with BrowserAdsScraper() as scraper:
        ads = scraper.search(keyword="nike", limit=20)
"""

import logging
import re
import time
from typing import List, Optional
from urllib.parse import quote_plus

from .models import Ad, AdCreative, AdTargeting

logger = logging.getLogger(__name__)

AD_LIBRARY_BASE = "https://www.facebook.com/ads/library/"


class BrowserAdsScraper:
    """
    Scrapes the Meta Ad Library using Playwright browser automation.

    This scraper works against the public website — no API token or
    developer verification is needed.  It launches a headless Chromium
    browser, navigates to the Ad Library, and extracts ad data from
    the rendered DOM.

    Usage::

        with BrowserAdsScraper(headless=True) as scraper:
            ads = scraper.search(keyword="nike", limit=20)
            for ad in ads:
                print(ad.page_name, ad.creative.body)
    """

    def __init__(self, headless: bool = True, slow_mo: int = 0) -> None:
        self.headless = headless
        self.slow_mo = slow_mo
        self._playwright = None
        self._browser = None

    def _ensure_browser(self):
        """Launch the browser if not already running."""
        if self._browser is None:
            from playwright.sync_api import sync_playwright
            self._playwright = sync_playwright().start()
            self._browser = self._playwright.chromium.launch(
                headless=self.headless,
                slow_mo=self.slow_mo,
                args=[
                    "--disable-blink-features=AutomationControlled",
                    "--no-sandbox",
                ],
            )
            logger.debug("Chromium browser launched (headless=%s)", self.headless)

    def _build_url(
        self,
        *,
        keyword: Optional[str] = None,
        page_url: Optional[str] = None,
        page_slug: Optional[str] = None,
        active_only: bool = False,
        country: str = "US",
        ad_type: str = "all",
    ) -> str:
        """Build the Ad Library search URL from parameters."""
        query = keyword or page_slug or ""
        if page_url and "facebook.com/" in page_url:
            # Extract slug from URL
            query = page_url.split("facebook.com/")[-1].strip("/")

        active_status = "active" if active_only else "all"

        url = (
            f"{AD_LIBRARY_BASE}"
            f"?active_status={active_status}"
            f"&ad_type={ad_type}"
            f"&country={country}"
            f"&q={quote_plus(query)}"
        )
        return url

    def search(
        self,
        *,
        keyword: Optional[str] = None,
        page_url: Optional[str] = None,
        page_slug: Optional[str] = None,
        limit: int = 20,
        active_only: bool = False,
        country: str = "US",
        ad_type: str = "all",
    ) -> List[Ad]:
        """
        Search the Meta Ad Library and return up to *limit* Ad objects.

        Exactly one of *keyword*, *page_url*, or *page_slug* must be provided.
        """
        provided = sum(x is not None for x in [keyword, page_url, page_slug])
        if provided != 1:
            raise ValueError(
                "Provide exactly one of: keyword, page_url, page_slug"
            )

        self._ensure_browser()

        url = self._build_url(
            keyword=keyword,
            page_url=page_url,
            page_slug=page_slug,
            active_only=active_only,
            country=country,
            ad_type=ad_type,
        )

        search_term = keyword or page_slug or page_url
        logger.info(
            "Browser scrape: %r  (limit=%d, country=%s)",
            search_term, limit, country,
        )
        logger.info("URL: %s", url)

        context = self._browser.new_context(
            viewport={"width": 1920, "height": 1080},
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
            locale="en-US",
        )
        page = context.new_page()

        try:
            # Navigate and wait for content
            page.goto(url, wait_until="networkidle", timeout=30000)
            logger.info("Page loaded. Waiting for ad results…")

            # Dismiss any cookie/login popups
            self._dismiss_popups(page)

            # Wait for ad cards to appear
            page.wait_for_timeout(3000)

            # Scroll to load enough ads
            ads = self._collect_ads(page, limit)

            logger.info("Collected %d ads via browser scraping.", len(ads))
            return ads

        except Exception as exc:
            logger.error("Browser scrape failed: %s", exc)
            raise
        finally:
            context.close()

    def _dismiss_popups(self, page) -> None:
        """Dismiss cookie consent or login dialogs if present."""
        try:
            # Common cookie consent buttons
            for selector in [
                'button:has-text("Allow all cookies")',
                'button:has-text("Accept All")',
                'button:has-text("Allow essential and optional cookies")',
                '[data-testid="cookie-policy-manage-dialog-accept-button"]',
                'button:has-text("Close")',
            ]:
                btn = page.locator(selector).first
                if btn.is_visible(timeout=1000):
                    btn.click()
                    logger.debug("Dismissed popup via: %s", selector)
                    page.wait_for_timeout(1000)
                    break
        except Exception:
            pass  # No popup found — continue

    def _collect_ads(self, page, limit: int) -> List[Ad]:
        """Scroll the page and extract ad cards until limit is reached."""
        ads: List[Ad] = []
        max_scroll_attempts = 15
        scroll_attempt = 0
        last_count = 0
        stale_rounds = 0

        while len(ads) < limit and scroll_attempt < max_scroll_attempts:
            # Extract ads currently visible on the page
            raw_ads = self._extract_ads_from_page(page)

            # Deduplicate by library_id and add new ones
            seen_ids = {ad.ad_archive_id for ad in ads if ad.ad_archive_id}
            for raw in raw_ads:
                if raw.ad_archive_id and raw.ad_archive_id in seen_ids:
                    continue
                if raw.ad_archive_id:
                    seen_ids.add(raw.ad_archive_id)
                ads.append(raw)
                if len(ads) >= limit:
                    break

            logger.info(
                "  Scroll %d — %d ads collected so far",
                scroll_attempt + 1, len(ads),
            )

            if len(ads) >= limit:
                break

            # Check for stale results (no new ads after scrolling)
            if len(ads) == last_count:
                stale_rounds += 1
                if stale_rounds >= 3:
                    logger.info("No new ads after %d scroll attempts. Stopping.", stale_rounds)
                    break
            else:
                stale_rounds = 0
            last_count = len(ads)

            # Scroll down to trigger infinite scroll
            page.evaluate("window.scrollBy(0, 1500)")
            page.wait_for_timeout(2500)
            scroll_attempt += 1

        return ads[:limit]

    def _extract_ads_from_page(self, page) -> List[Ad]:
        """Extract all ad data from the current page DOM."""
        # Use JavaScript to extract structured data from the page
        raw_data = page.evaluate("""
        () => {
            const ads = [];

            // Find all elements containing "Library ID:" text
            const allSpans = document.querySelectorAll('span');
            const libraryIdSpans = [];
            for (const span of allSpans) {
                if (span.textContent.includes('Library ID:')) {
                    libraryIdSpans.push(span);
                }
            }

            for (const libSpan of libraryIdSpans) {
                try {
                    // Extract Library ID
                    const libText = libSpan.textContent.trim();
                    const idMatch = libText.match(/Library ID:\\s*(\\d+)/);
                    const libraryId = idMatch ? idMatch[1] : null;
                    if (!libraryId) continue;

                    // Walk up to find the ad card container
                    let card = libSpan;
                    for (let i = 0; i < 20; i++) {
                        if (!card.parentElement) break;
                        card = card.parentElement;
                        // Ad cards are typically large divs
                        if (card.offsetHeight > 200 && card.offsetWidth > 300) break;
                    }

                    // Extract page name — look for links to facebook pages
                    let pageName = null;
                    let pageUrl = null;
                    const links = card.querySelectorAll('a[href*="facebook.com/"]');
                    for (const link of links) {
                        const href = link.getAttribute('href') || '';
                        // Skip the "ads/library" link itself
                        if (href.includes('/ads/library')) continue;
                        if (link.textContent.trim().length > 0 && link.textContent.trim().length < 100) {
                            pageName = link.textContent.trim();
                            pageUrl = href;
                            break;
                        }
                    }

                    // Extract start date
                    let startDate = null;
                    const allText = card.innerText;
                    const dateMatch = allText.match(/Started running on\\s+([A-Za-z]+ \\d{1,2},\\s*\\d{4})/);
                    if (dateMatch) {
                        startDate = dateMatch[1];
                    }

                    // Extract ad body text
                    // Look for the main descriptive text block
                    let bodyText = null;
                    const divs = card.querySelectorAll('div[style*="webkit-line-clamp"], div[role="button"]');
                    for (const div of divs) {
                        const text = div.textContent.trim();
                        if (text.length > 20 && text.length < 2000 && 
                            !text.includes('Library ID') && 
                            !text.includes('Started running') &&
                            !text.includes('About this ad')) {
                            bodyText = text;
                            break;
                        }
                    }

                    // Fallback: look for longer text blocks in the card
                    if (!bodyText) {
                        const allDivs = card.querySelectorAll('div');
                        for (const div of allDivs) {
                            if (div.children.length === 0) {  // leaf text node
                                const text = div.textContent.trim();
                                if (text.length > 30 && text.length < 2000 &&
                                    !text.includes('Library ID') &&
                                    !text.includes('Started running') &&
                                    !text.includes('About this ad') &&
                                    !text.includes('Disclaimer')) {
                                    bodyText = text;
                                    break;
                                }
                            }
                        }
                    }

                    // Extract platform info
                    let platforms = [];
                    if (allText.toLowerCase().includes('facebook')) platforms.push('facebook');
                    if (allText.toLowerCase().includes('instagram')) platforms.push('instagram');
                    if (allText.toLowerCase().includes('messenger')) platforms.push('messenger');
                    if (allText.toLowerCase().includes('audience network')) platforms.push('audience_network');

                    // Extract status (active/inactive)
                    const isActive = allText.toLowerCase().includes('active') && 
                                     !allText.toLowerCase().includes('inactive');

                    // Extract images
                    const images = [];
                    const imgElements = card.querySelectorAll('img');
                    for (const img of imgElements) {
                        const src = img.getAttribute('src') || '';
                        if (src && !src.includes('emoji') && !src.includes('profile') && 
                            img.offsetWidth > 50 && img.offsetHeight > 50) {
                            images.push(src);
                        }
                    }

                    // Extract CTA button text
                    let ctaText = null;
                    const buttons = card.querySelectorAll('div[role="button"], a[role="button"]');
                    for (const btn of buttons) {
                        const text = btn.textContent.trim();
                        if (['Shop Now', 'Learn More', 'Sign Up', 'Download', 'Book Now',
                             'Contact Us', 'Apply Now', 'Get Offer', 'Subscribe', 'Watch More',
                             'Install Now', 'Buy Now', 'Order Now', 'Get Quote', 'See More',
                             'Play Game', 'Use App', 'Send Message', 'Get Directions'].includes(text)) {
                            ctaText = text;
                            break;
                        }
                    }

                    // Extract link URL
                    let linkUrl = null;
                    const externalLinks = card.querySelectorAll('a[href]');
                    for (const link of externalLinks) {
                        const href = link.getAttribute('href') || '';
                        if (href && !href.includes('facebook.com') && 
                            !href.includes('instagram.com') && href.startsWith('http')) {
                            linkUrl = href;
                            break;
                        }
                    }

                    // Check for "multiple versions" note
                    const hasMultipleVersions = allText.includes('multiple versions');

                    ads.push({
                        library_id: libraryId,
                        page_name: pageName,
                        page_url: pageUrl,
                        start_date: startDate,
                        body: bodyText,
                        platforms: platforms,
                        is_active: isActive,
                        images: images,
                        cta_text: ctaText,
                        link_url: linkUrl,
                        has_multiple_versions: hasMultipleVersions,
                    });

                } catch (e) {
                    // Skip this card on error
                    console.warn('Failed to parse ad card:', e);
                }
            }

            return ads;
        }
        """)

        # Convert raw JS data to Ad objects
        ads: List[Ad] = []
        for raw in raw_data:
            try:
                library_id = raw.get("library_id", "")
                ad = Ad(
                    ad_id=None,
                    ad_archive_id=library_id,
                    page_id=None,
                    page_name=raw.get("page_name"),
                    page_url=raw.get("page_url"),
                    is_active=raw.get("is_active"),
                    start_date=raw.get("start_date"),
                    end_date=None,
                    spend_range=None,  # Not available on public page
                    impressions_range=None,  # Not available on public page
                    currency=None,
                    ad_category=None,
                    funding_entity=None,
                    creative=AdCreative(
                        body=raw.get("body"),
                        title=None,
                        caption=None,
                        cta_text=raw.get("cta_text"),
                        link_url=raw.get("link_url"),
                        image_urls=raw.get("images", []),
                        video_urls=[],
                    ),
                    targeting=AdTargeting(),  # Not available on public page
                    publisher_platforms=raw.get("platforms", []),
                    library_url=f"https://www.facebook.com/ads/library/?id={library_id}" if library_id else None,
                )
                ads.append(ad)
            except Exception as exc:
                logger.warning("Failed to convert raw ad data: %s", exc)

        return ads

    def close(self) -> None:
        """Close the browser and Playwright instance."""
        if self._browser:
            self._browser.close()
            self._browser = None
        if self._playwright:
            self._playwright.stop()
            self._playwright = None

    def __enter__(self) -> "BrowserAdsScraper":
        return self

    def __exit__(self, *args) -> None:
        self.close()
