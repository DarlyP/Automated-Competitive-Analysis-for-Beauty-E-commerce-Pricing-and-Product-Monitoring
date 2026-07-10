"""
Main Runner – Collects skincare ads from Facebook Ad Library & TikTok Creative Center
for stores: Beautyhaul, Dandanku, Guardian, Sociolla, Watson.

Enriches with product/brand/price extraction and outputs CSV files.
"""
import sys
import logging
import yaml
import pandas as pd
from pathlib import Path
from datetime import datetime

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("runner")

# Paths
PROJECT_DIR = Path(__file__).parent
CONFIG_DIR = PROJECT_DIR / "config"
OUTPUT_DIR = PROJECT_DIR / "output"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

# Add project root to path
sys.path.insert(0, str(PROJECT_DIR))


def load_config():
    """Load settings and keywords YAML configs."""
    with open(CONFIG_DIR / "settings.yaml", "r", encoding="utf-8") as f:
        settings = yaml.safe_load(f)
    with open(CONFIG_DIR / "keywords.yaml", "r", encoding="utf-8") as f:
        keywords = yaml.safe_load(f)
    return settings, keywords


def enrich_with_extraction(ads: list[dict]) -> list[dict]:
    """Apply price & product extraction to each ad record."""
    from src.extraction.price_extractor import extract_prices
    from src.extraction.product_extractor import extract_product_info

    for ad in ads:
        text = (ad.get("ad_title") or "") + " " + (ad.get("ad_body_text") or "")

        # Price extraction
        price_info = extract_prices(text)
        ad.update(price_info)

        # Product extraction
        product_info = extract_product_info(text)
        ad.update(product_info)

    return ads


def save_csv(ads: list[dict], filename: str):
    """Save ads list to CSV file."""
    if not ads:
        logger.warning(f"No data to save for {filename}")
        return

    df = pd.DataFrame(ads)

    # Ensure consistent column order matching the implementation plan
    columns = [
        # A. General
        "ad_id", "platform", "store_name", "page_name", "scrape_date",
        # B. Content
        "ad_title", "ad_body_text", "ad_cta", "ad_url", "media_type", "media_url",
        # C. Product & Price
        "product_name", "brand", "product_category",
        "price_original", "price_promo", "discount_percentage",
        "price_currency", "promo_type", "promo_keywords",
        # D. Time & Status
        "ad_start_date", "ad_end_date", "ad_status", "ad_duration_days",
        # E. Targeting
        "target_country", "target_age_range", "target_gender", "impressions_range",
        # F. Engagement
        "likes", "comments", "shares", "views",
    ]

    # Add any missing columns
    for col in columns:
        if col not in df.columns:
            df[col] = None

    # Reorder
    df = df[columns]

    filepath = OUTPUT_DIR / filename
    df.to_csv(filepath, index=False, encoding="utf-8-sig")
    logger.info(f"✅ Saved {len(df)} records → {filepath}")
    return filepath


def run_facebook_collection(settings, keywords):
    """Run Facebook Ad Library collection."""
    from src.browser.browser_manager import BrowserManager
    from src.collectors.facebook_collector import FacebookAdCollector

    all_fb_ads = []
    collection_config = settings.get("collection", {})
    stores = settings.get("stores", [])

    with BrowserManager() as browser:
        page = browser.get_page()
        collector = FacebookAdCollector(page, collection_config)

        for store in stores:
            store_name = store["name"]
            store_keywords = keywords.get("facebook_keywords", {}).get(store_name, [])

            if not store_keywords:
                logger.warning(f"[Facebook] No keywords for store: {store_name}")
                continue

            logger.info(f"\n{'='*60}")
            logger.info(f"[Facebook] Collecting ads for: {store['display_name']}")
            logger.info(f"{'='*60}")

            ads = collector.collect_for_store(store_name, store_keywords)
            all_fb_ads.extend(ads)

            logger.info(
                f"[Facebook] {store['display_name']}: {len(ads)} ads collected, "
                f"total so far: {len(all_fb_ads)}"
            )
            # Checkpoint save
            save_csv(all_fb_ads, "facebook_ads_skincare_partial.csv")

    return all_fb_ads


def run_tiktok_collection(settings, keywords):
    """Run TikTok Creative Center collection."""
    from src.browser.browser_manager import BrowserManager
    from src.collectors.tiktok_collector import TikTokAdCollector

    all_tt_ads = []
    collection_config = settings.get("collection", {})
    stores = settings.get("stores", [])

    with BrowserManager() as browser:
        page = browser.get_page()
        collector = TikTokAdCollector(page, collection_config)

        for store in stores:
            store_name = store["name"]
            store_keywords = keywords.get("tiktok_keywords", {}).get(store_name, [])

            if not store_keywords:
                logger.warning(f"[TikTok] No keywords for store: {store_name}")
                continue

            logger.info(f"\n{'='*60}")
            logger.info(f"[TikTok] Collecting ads for: {store['display_name']}")
            logger.info(f"{'='*60}")

            ads = collector.collect_for_store(store_name, store_keywords)
            all_tt_ads.extend(ads)

            logger.info(
                f"[TikTok] {store['display_name']}: {len(ads)} ads collected, "
                f"total so far: {len(all_tt_ads)}"
            )
            # Checkpoint save
            save_csv(all_tt_ads, "tiktok_ads_skincare_partial.csv")

    return all_tt_ads


def main():
    logger.info("=" * 70)
    logger.info("  Skincare Ad Collection – Facebook Ad Library & TikTok Creative Center")
    logger.info(f"  Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    logger.info("=" * 70)

    settings, keywords = load_config()
    output_cfg = settings.get("output", {})

    # ── Facebook Collection ──────────────────────────────────
    logger.info("\n\n🔵 PHASE 1: Facebook Ad Library Collection")
    logger.info("─" * 50)
    try:
        fb_ads = run_facebook_collection(settings, keywords)
        fb_ads = enrich_with_extraction(fb_ads)
        fb_file = save_csv(fb_ads, output_cfg.get("facebook_filename", "facebook_ads_skincare.csv"))
    except Exception as e:
        logger.error(f"Facebook collection failed: {e}")
        fb_ads = []

    # ── TikTok Collection ────────────────────────────────────
    logger.info("\n\n🔴 PHASE 2: TikTok Creative Center Collection")
    logger.info("─" * 50)
    try:
        tt_ads = run_tiktok_collection(settings, keywords)
        tt_ads = enrich_with_extraction(tt_ads)
        tt_file = save_csv(tt_ads, output_cfg.get("tiktok_filename", "tiktok_ads_skincare.csv"))
    except Exception as e:
        logger.error(f"TikTok collection failed: {e}")
        tt_ads = []

    # ── Combined ─────────────────────────────────────────────
    logger.info("\n\n🟢 PHASE 3: Combining Data")
    logger.info("─" * 50)
    combined = fb_ads + tt_ads
    if combined:
        combined_file = save_csv(
            combined,
            output_cfg.get("combined_filename", "combined_ads_skincare.csv"),
        )

    # ── Summary ──────────────────────────────────────────────
    logger.info("\n\n" + "=" * 70)
    logger.info("  COLLECTION SUMMARY")
    logger.info("=" * 70)
    logger.info(f"  Facebook ads: {len(fb_ads)}")
    logger.info(f"  TikTok ads:   {len(tt_ads)}")
    logger.info(f"  Combined:     {len(combined)}")
    logger.info(f"  Output dir:   {OUTPUT_DIR}")
    logger.info("=" * 70)

    # Per-store breakdown
    if combined:
        df = pd.DataFrame(combined)
        for platform in ["facebook", "tiktok"]:
            pf_data = df[df["platform"] == platform]
            logger.info(f"\n  [{platform.upper()}] Per-store breakdown:")
            for store_name in pf_data["store_name"].unique():
                count = len(pf_data[pf_data["store_name"] == store_name])
                logger.info(f"    {store_name}: {count} ads")


if __name__ == "__main__":
    main()
