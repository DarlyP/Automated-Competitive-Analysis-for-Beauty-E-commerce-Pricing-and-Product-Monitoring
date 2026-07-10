"""
TikTok Creative Center Collector — Enhanced version.
Uses non-headless browser since TikTok blocks headless mode.
Also attempts to use TikTok's internal API endpoints.
"""
import re
import json
import time
import random
import logging
import hashlib
import requests
from datetime import datetime
from typing import Optional
from playwright.sync_api import Page, TimeoutError as PlaywrightTimeout

logger = logging.getLogger(__name__)


class TikTokAdCollector:
    """Collects ad data from TikTok Creative Center Top Ads."""

    BASE_URL = (
        "https://ads.tiktok.com/business/creativecenter/"
        "inspiration/topads/pc/en"
    )

    # TikTok Creative Center internal API endpoint (may break)
    API_URL = (
        "https://ads.tiktok.com/creative_radar_api/v1/top_ads/list"
    )

    def __init__(self, page: Page, config: dict):
        self.page = page
        self.config = config

    def collect_for_store(self, store_name: str, keywords: list[str]) -> list[dict]:
        """Collect ads for a specific store."""
        store_ads = {}

        # Strategy 1: Try API-based collection first
        logger.info(f"[TikTok] Attempting API-based collection for store: {store_name}")
        for keyword in keywords:
            try:
                api_ads = self._collect_via_api(keyword, store_name)
                for ad in api_ads:
                    aid = ad.get("ad_id")
                    if aid and aid not in store_ads:
                        store_ads[aid] = ad
                logger.info(
                    f"[TikTok API] keyword='{keyword}': {len(api_ads)} ads, "
                    f"unique: {len(store_ads)}"
                )
            except Exception as e:
                logger.debug(f"[TikTok API] Failed for '{keyword}': {e}")

            time.sleep(random.uniform(1, 2))

        # Strategy 2: Browser-based collection
        if len(store_ads) == 0:
            logger.info(f"[TikTok] Falling back to browser-based collection")
            for keyword in keywords:
                try:
                    browser_ads = self._collect_via_browser(keyword, store_name)
                    for ad in browser_ads:
                        aid = ad.get("ad_id")
                        if aid and aid not in store_ads:
                            store_ads[aid] = ad
                    logger.info(
                        f"[TikTok Browser] keyword='{keyword}': {len(browser_ads)} ads"
                    )
                except Exception as e:
                    logger.debug(f"[TikTok Browser] Failed for '{keyword}': {e}")

                delay = self.config.get("delay_between_queries_seconds", 5)
                time.sleep(random.uniform(delay * 0.8, delay * 1.2))

        result = list(store_ads.values())
        logger.info(f"[TikTok] Store '{store_name}': {len(result)} total unique ads")
        return result

    def _collect_via_api(self, keyword: str, store_name: str) -> list[dict]:
        """Try to collect ads via TikTok's internal API endpoint."""
        ads = []
        now = datetime.now().strftime("%Y-%m-%d")

        # First, navigate to the page to get cookies
        try:
            self.page.goto(self.BASE_URL, wait_until="domcontentloaded", timeout=20000)
            time.sleep(3)
        except Exception:
            pass

        # Get cookies from browser context
        cookies = self.page.context.cookies()
        cookie_str = "; ".join([f"{c['name']}={c['value']}" for c in cookies])

        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "application/json, text/plain, */*",
            "Accept-Language": "en-US,en;q=0.9",
            "Referer": self.BASE_URL,
            "Origin": "https://ads.tiktok.com",
            "Cookie": cookie_str,
        }

        page_num = 1
        max_pages = 50

        while page_num <= max_pages:
            params = {
                "period": 30,
                "page": page_num,
                "limit": 20,
                "order_field": "like",
                "order_type": "desc",
                "country_code": "ID",
                "industry_key": "beauty_personal_care",
                "keyword": keyword,
            }

            try:
                resp = requests.get(
                    self.API_URL,
                    params=params,
                    headers=headers,
                    timeout=15,
                )
                if resp.status_code != 200:
                    logger.debug(f"[TikTok API] Status {resp.status_code}")
                    break

                data = resp.json()
                if data.get("code") != 0:
                    logger.debug(f"[TikTok API] Error: {data.get('msg')}")
                    break

                items = data.get("data", {}).get("materials", [])
                if not items:
                    break

                for item in items:
                    ad_data = self._parse_api_item(item, store_name, now)
                    if ad_data:
                        ads.append(ad_data)

                # Check if there are more pages
                total = data.get("data", {}).get("pagination", {}).get("total_count", 0)
                if page_num * 20 >= total:
                    break

                page_num += 1
                time.sleep(random.uniform(0.5, 1.5))

            except requests.RequestException as e:
                logger.debug(f"[TikTok API] Request error: {e}")
                break

        return ads

    def _parse_api_item(self, item: dict, store_name: str, scrape_date: str) -> Optional[dict]:
        """Parse a TikTok API response item into our schema."""
        try:
            ad_id = f"tt_{item.get('id', hashlib.md5(str(item).encode()).hexdigest()[:12])}"

            return {
                "ad_id": ad_id,
                "platform": "tiktok",
                "store_name": store_name,
                "page_name": item.get("brand_name") or item.get("advertiser_name"),
                "scrape_date": scrape_date,
                "ad_title": item.get("title") or item.get("ad_title"),
                "ad_body_text": item.get("caption") or item.get("ad_text"),
                "ad_cta": item.get("cta_text"),
                "ad_url": item.get("landing_page_url"),
                "media_type": "video",
                "media_url": item.get("video_url") or item.get("cover_url"),
                "ad_start_date": None,
                "ad_end_date": None,
                "ad_status": None,
                "ad_duration_days": None,
                "target_country": "Indonesia",
                "target_age_range": None,
                "target_gender": None,
                "impressions_range": None,
                "likes": item.get("like_cnt") or item.get("like"),
                "comments": item.get("comment_cnt") or item.get("comment"),
                "shares": item.get("share_cnt") or item.get("share"),
                "views": item.get("show_cnt") or item.get("vv"),
            }
        except Exception as e:
            logger.debug(f"[TikTok API] Parse error: {e}")
            return None

    def _collect_via_browser(self, keyword: str, store_name: str) -> list[dict]:
        """Collect ads via browser automation."""
        logger.info(f"[TikTok Browser] Searching: '{keyword}'")

        try:
            self.page.goto(self.BASE_URL, wait_until="domcontentloaded", timeout=30000)
            time.sleep(5)  # TikTok loads slowly
        except PlaywrightTimeout:
            logger.warning("[TikTok Browser] Page load timeout")
            return []

        # Wait for content to render
        try:
            self.page.wait_for_selector(
                'div[class*="Card"], div[class*="card"], div[class*="item"]',
                timeout=15000,
            )
        except PlaywrightTimeout:
            logger.warning("[TikTok Browser] No cards found on page")
            # Try to see what's on the page
            try:
                body_text = self.page.inner_text("body")
                if body_text.strip():
                    logger.info(f"[TikTok Browser] Page has content: {len(body_text)} chars")
                else:
                    logger.warning("[TikTok Browser] Page is empty/blocked")
            except Exception:
                pass
            return []

        # Try to search for keyword
        try:
            search = self.page.locator('input[placeholder*="Search"], input[type="text"]')
            if search.count() > 0:
                search.first.fill(keyword)
                search.first.press("Enter")
                time.sleep(3)
        except Exception:
            pass

        # Scroll and collect
        min_pause = self.config.get("scroll_pause_seconds_min", 2)
        max_pause = self.config.get("scroll_pause_seconds_max", 4)
        stop_cycles = self.config.get("no_new_results_stop_cycles", 5)
        max_scrolls = self.config.get("maximum_scroll_cycles", 50)
        max_records = self.config.get("maximum_records_per_query", 500)

        all_ads = {}
        no_new_count = 0

        for cycle in range(max_scrolls):
            current_ads = self._extract_browser_ads(store_name)
            new_count = 0
            for ad in current_ads:
                aid = ad.get("ad_id")
                if aid and aid not in all_ads:
                    all_ads[aid] = ad
                    new_count += 1

            if new_count == 0:
                no_new_count += 1
            else:
                no_new_count = 0

            logger.info(f"[TikTok Browser] Cycle {cycle + 1}: +{new_count}, total {len(all_ads)}")

            if len(all_ads) >= max_records or no_new_count >= stop_cycles:
                break

            self.page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            time.sleep(random.uniform(min_pause, max_pause))

        return list(all_ads.values())

    def _extract_browser_ads(self, store_name: str) -> list[dict]:
        """Extract ad data from browser page."""
        ads = []
        now = datetime.now().strftime("%Y-%m-%d")

        try:
            cards = self.page.query_selector_all(
                'div[class*="CardPc"], div[class*="card-pc"], '
                'div[class*="creative-card"], div[class*="topads-card"]'
            )

            if not cards:
                cards = self.page.query_selector_all('div[class*="Card"]')

            for card in cards:
                try:
                    text = card.inner_text() or ""
                    if not text.strip() or len(text.strip()) < 5:
                        continue

                    content_hash = hashlib.md5(text.encode("utf-8")).hexdigest()[:12]
                    ad_id = f"tt_{content_hash}"

                    # Try to extract metrics from text
                    likes = self._extract_metric(text, r"(\d+[.,]?\d*[KkMm]?)\s*(?:likes?|❤)")
                    comments = self._extract_metric(text, r"(\d+[.,]?\d*[KkMm]?)\s*(?:comments?|💬)")
                    shares = self._extract_metric(text, r"(\d+[.,]?\d*[KkMm]?)\s*(?:shares?)")
                    views = self._extract_metric(text, r"(\d+[.,]?\d*[KkMm]?)\s*(?:views?)")

                    lines = [l.strip() for l in text.split("\n") if l.strip()]
                    title = lines[0] if lines and len(lines[0]) > 3 else None

                    ads.append({
                        "ad_id": ad_id,
                        "platform": "tiktok",
                        "store_name": store_name,
                        "page_name": None,
                        "scrape_date": now,
                        "ad_title": title[:200] if title else None,
                        "ad_body_text": text[:500],
                        "ad_cta": None,
                        "ad_url": None,
                        "media_type": "video",
                        "media_url": None,
                        "ad_start_date": None,
                        "ad_end_date": None,
                        "ad_status": None,
                        "ad_duration_days": None,
                        "target_country": "Indonesia",
                        "target_age_range": None,
                        "target_gender": None,
                        "impressions_range": None,
                        "likes": likes,
                        "comments": comments,
                        "shares": shares,
                        "views": views,
                    })
                except Exception as e:
                    logger.debug(f"[TikTok Browser] Card parse error: {e}")

        except Exception as e:
            logger.warning(f"[TikTok Browser] Extraction error: {e}")

        return ads

    def _extract_metric(self, text: str, pattern: str) -> Optional[int]:
        m = re.search(pattern, text, re.IGNORECASE)
        if m:
            return self._parse_metric(m.group(1))
        return None

    @staticmethod
    def _parse_metric(raw: str) -> Optional[int]:
        if not raw:
            return None
        raw = raw.strip().replace(",", ".")
        try:
            if raw.upper().endswith("K"):
                return int(float(raw[:-1]) * 1_000)
            elif raw.upper().endswith("M"):
                return int(float(raw[:-1]) * 1_000_000)
            return int(float(raw))
        except ValueError:
            return None
