"""
Facebook Ad Library Collector — Text-based extraction approach.
Uses page full text split by "ID Galeri" boundaries for robust parsing.
"""
import re
import time
import random
import logging
from datetime import datetime
from typing import Optional
from playwright.sync_api import Page, TimeoutError as PlaywrightTimeout

logger = logging.getLogger(__name__)


class FacebookAdCollector:
    """Collects ad data from Facebook Ad Library for given search terms."""

    BASE_URL = (
        "https://www.facebook.com/ads/library/"
        "?active_status=all&ad_type=all&country=ID&q={query}"
    )

    def __init__(self, page: Page, config: dict):
        self.page = page
        self.config = config

    def collect_for_store(self, store_name: str, keywords: list[str]) -> list[dict]:
        """Collect ads for a specific store using multiple keyword searches."""
        store_ads = {}
        for keyword in keywords:
            logger.info(f"[Facebook] Searching: '{keyword}' for store: {store_name}")
            try:
                ads = self._search_keyword(keyword, store_name)
                for ad in ads:
                    aid = ad.get("ad_id")
                    if aid and aid not in store_ads:
                        store_ads[aid] = ad
                logger.info(
                    f"[Facebook] keyword='{keyword}': {len(ads)} ads found, "
                    f"unique so far: {len(store_ads)}"
                )
            except Exception as e:
                logger.error(f"[Facebook] Error searching '{keyword}': {e}", exc_info=True)

            delay = self.config.get("delay_between_queries_seconds", 5)
            time.sleep(random.uniform(delay * 0.8, delay * 1.2))

        result = list(store_ads.values())
        logger.info(f"[Facebook] Store '{store_name}': {len(result)} total unique ads")
        return result

    def _search_keyword(self, keyword: str, store_name: str) -> list[dict]:
        """Navigate to search URL and extract ads via scrolling + text parsing."""
        url = self.BASE_URL.format(query=keyword.replace(" ", "+"))
        logger.info(f"[Facebook] Navigating to: {url}")

        try:
            self.page.goto(url, wait_until="domcontentloaded", timeout=30000)
            time.sleep(5)
        except PlaywrightTimeout:
            logger.warning(f"[Facebook] Timeout loading: {keyword}")
            return []

        # Check redirect to login
        current_url = self.page.url.lower()
        if "login" in current_url and "ads/library" not in current_url:
            logger.warning("[Facebook] Redirected to login page")
            return []

        # Check for actual blocking
        try:
            body_text = self.page.inner_text("body")
            for phrase in ["you're temporarily blocked", "unusual traffic", "try again later"]:
                if phrase in body_text.lower():
                    logger.warning(f"[Facebook] Blocked: '{phrase}'")
                    return []
        except Exception:
            pass

        # Scroll to load all ads
        min_pause = self.config.get("scroll_pause_seconds_min", 2)
        max_pause = self.config.get("scroll_pause_seconds_max", 4)
        stop_cycles = self.config.get("no_new_results_stop_cycles", 5)
        max_scrolls = self.config.get("maximum_scroll_cycles", 200)

        prev_id_count = 0
        no_new_count = 0

        for cycle in range(max_scrolls):
            # Check how many ad IDs are on the page now using JS to avoid IPC overhead
            current_count = self.page.evaluate("""
                () => {
                    const text = document.body.innerText || '';
                    const idGaleri = text.match(/ID Galeri[:\\s]*\\d{10,20}/g) || [];
                    const libraryId = text.match(/Library ID[:\\s]*\\d{10,20}/g) || [];
                    const allMatches = [...idGaleri, ...libraryId];
                    return new Set(allMatches).size;
                }
            """)

            if current_count == prev_id_count:
                no_new_count += 1
            else:
                no_new_count = 0
                prev_id_count = current_count

            logger.info(f"[Facebook] Scroll {cycle + 1}: {current_count} unique ads on page")

            if no_new_count >= stop_cycles:
                logger.info(f"[Facebook] No new ads for {stop_cycles} scrolls. Done scrolling.")
                break

            max_records = self.config.get("maximum_records_per_query", 2000)
            if current_count >= max_records:
                logger.info(f"[Facebook] Reached maximum records limit ({max_records}). Done scrolling.")
                break

            # Scroll down
            self.page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            time.sleep(random.uniform(min_pause, max_pause))

            # Try "See more results" buttons
            try:
                see_more = self.page.locator(
                    'div[role="button"]:has-text("See more"), '
                    'div[role="button"]:has-text("Lihat lebih"), '
                    'a:has-text("See More Results")'
                )
                if see_more.count() > 0:
                    see_more.first.click()
                    time.sleep(random.uniform(1.5, 3))
            except Exception:
                pass

        # Now extract all ads from the final page text
        final_text = self.page.inner_text("body")
        ads = self._parse_ads_from_text(final_text, store_name)
        logger.info(f"[Facebook] Extracted {len(ads)} ads from page text")
        return ads

    def _parse_ads_from_text(self, full_text: str, store_name: str) -> list[dict]:
        """Parse ads from the full page text by splitting on 'ID Galeri' boundaries."""
        now = datetime.now().strftime("%Y-%m-%d")

        # Split text into blocks, each starting with "ID Galeri"
        blocks = re.split(r"(?=ID Galeri[:\s]*\d{10,20})", full_text)

        ads = []
        for block in blocks:
            if "ID Galeri" not in block:
                continue

            ad = self._parse_ad_block(block, store_name, now)
            if ad:
                ads.append(ad)

        return ads

    def _parse_ad_block(self, block: str, store_name: str, scrape_date: str) -> Optional[dict]:
        """Parse a single ad block text into structured data."""
        # Extract Ad Library ID
        id_match = re.search(r"ID Galeri[:\s]*(\d{10,20})", block)
        if not id_match:
            id_match = re.search(r"Library ID[:\s]*(\d{10,20})", block)
        if not id_match:
            return None

        ad_library_id = id_match.group(1)
        ad_id = f"fb_{ad_library_id}"

        # Split block into lines
        lines = [l.strip() for l in block.split("\n") if l.strip() and l.strip() != "\u200b"]

        # Status
        ad_status = "unknown"
        if "Aktif" in block or "Active" in block:
            ad_status = "active"
        elif "Tidak aktif" in block or "Inactive" in block:
            ad_status = "inactive"

        # Start date
        ad_start_date = None
        date_match = re.search(
            r"(?:Mulai (?:dijalankan|ditayangkan) pada)\s+(.+?)(?:\s*$|\s*\n)",
            block,
            re.MULTILINE,
        )
        if date_match:
            ad_start_date = date_match.group(1).strip()
        else:
            # Try date range format: "2 Jun 2026 - 1 Jul 2026"
            range_match = re.search(
                r"(\d{1,2}\s+\w+\s+\d{4})\s*[-–]\s*(\d{1,2}\s+\w+\s+\d{4})",
                block,
            )
            if range_match:
                ad_start_date = range_match.group(1)

        # End date (from date range)
        ad_end_date = None
        if range_match := re.search(
            r"(\d{1,2}\s+\w+\s+\d{4})\s*[-–]\s*(\d{1,2}\s+\w+\s+\d{4})", block
        ):
            ad_end_date = range_match.group(2)

        # Duration
        ad_duration_days = None
        dur_match = re.search(
            r"Total waktu aktif[:\s]*(\d+)\s*(hari|jam|days?|hours?)",
            block,
            re.IGNORECASE,
        )
        if dur_match:
            val = int(dur_match.group(1))
            unit = dur_match.group(2).lower()
            ad_duration_days = max(1, val // 24) if ("jam" in unit or "hour" in unit) else val

        # Page name (advertiser) — comes after "Lihat Detail Iklan"
        page_name = None
        found_detail = False
        for line in lines:
            if "Lihat Detail Iklan" in line:
                found_detail = True
                continue
            if found_detail and line not in (
                "Bersponsor", "Sponsored", "Aktif", "Active",
                "Platform", "Buka Menu Pilihan",
            ) and len(line) > 1 and not line.startswith("ID Galeri"):
                page_name = line
                break

        # Ad body text — everything after "Bersponsor" / "Sponsored"
        ad_body_lines = []
        found_sponsor = False
        for line in lines:
            if line in ("Bersponsor", "Sponsored"):
                found_sponsor = True
                continue
            if found_sponsor:
                # Stop at footer-like content
                if any(
                    line.startswith(s)
                    for s in [
                        "Maaf, kami",
                        "Pelajari selengkapnya",
                        "ID Galeri",
                        "Aktif",
                        "Tidak aktif",
                    ]
                ):
                    break
                ad_body_lines.append(line)

        ad_body = "\n".join(ad_body_lines) if ad_body_lines else None
        ad_title = ad_body_lines[0] if ad_body_lines else None

        # CTA
        ad_cta = None
        cta_match = re.search(
            r"\b(Shop Now|Belanja sek(?:arang)?|Learn More|Selengkapnya|"
            r"Sign Up|Daftar|Download|Unduh|Contact Us|Hubungi|"
            r"Apply Now|Book Now|Get Offer|Order Now|Pesan Sekarang|"
            r"Beli Sekarang|Install Now|Get Quote|See Menu|Watch More)\b",
            block,
            re.IGNORECASE,
        )
        if cta_match:
            ad_cta = cta_match.group(1)

        # URL — extract from text (usually domain visible in ad)
        ad_url = None
        url_match = re.search(r"(https?://\S+)", block)
        if url_match:
            ad_url = url_match.group(1)
        else:
            # Try domain pattern
            domain_match = re.search(
                r"\b([\w.-]+\.(?:com|co\.id|id|shop|store)(?:/\S*)?)\b",
                block,
                re.IGNORECASE,
            )
            if domain_match:
                ad_url = domain_match.group(1)

        # Media type
        media_type = "unknown"
        if "beberapa versi" in block.lower() or "multiple versions" in block.lower():
            media_type = "carousel"
        elif "Maaf, kami mengalami kesulitan memutar" in block:
            media_type = "video"

        # Impressions
        impressions_range = None
        imp_match = re.search(
            r"(\d+[KkMm]?\s*[-–]\s*\d+[KkMm]?)\s*(?:impressions?|tayangan)",
            block,
            re.IGNORECASE,
        )
        if imp_match:
            impressions_range = imp_match.group(1)

        # Targeting
        target_gender = None
        if re.search(r"\b(female|wanita|perempuan)\b", block, re.IGNORECASE):
            target_gender = "female"
        elif re.search(r"\b(male|pria|laki)\b", block, re.IGNORECASE):
            target_gender = "male"

        target_age_range = None
        age_match = re.search(r"(\d{2}\s*[-–]\s*\d{2,3})\s*(?:tahun|years?|yo)", block)
        if age_match:
            target_age_range = age_match.group(1)

        return {
            "ad_id": ad_id,
            "platform": "facebook",
            "store_name": store_name,
            "page_name": page_name,
            "scrape_date": scrape_date,
            "ad_title": ad_title[:200] if ad_title else None,
            "ad_body_text": ad_body[:500] if ad_body else None,
            "ad_cta": ad_cta,
            "ad_url": ad_url,
            "media_type": media_type,
            "media_url": None,  # Can't reliably get from text
            "ad_start_date": ad_start_date,
            "ad_end_date": ad_end_date,
            "ad_status": ad_status,
            "ad_duration_days": ad_duration_days,
            "target_country": "Indonesia",
            "target_age_range": target_age_range,
            "target_gender": target_gender,
            "impressions_range": impressions_range,
            "likes": None,
            "comments": None,
            "shares": None,
            "views": None,
        }
