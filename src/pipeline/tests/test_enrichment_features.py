import pytest
import polars as pl
from pathlib import Path
from src.enrichment.cross_source_lookup import enrich_missing_data, fetch_url, check_web_availability
from src.size_parser import parse_size_and_pack
from src.taxonomy import map_category
from src.market_metrics import calculate_market_metrics
from src.product_matching import generate_product_ids
from src.config import config
from src.io_utils import setup_logger

def test_internal_exact_match_enrichment():
    df = pl.DataFrame([
        {
            "record_id": "r1", "platform": "P1", "source_product_id": "s1", "cross_market_product_id": "c1",
            "match_status": "EXACT", "category_l1": "SKINCARE", "size_value": 50, "size_unit": "ml",
            "brand_clean": "BrandA"
        },
        {
            "record_id": "r2", "platform": "P2", "source_product_id": "s2", "cross_market_product_id": "c1",
            "match_status": "EXACT", "category_l1": None, "size_value": None, "size_unit": None,
            "brand_clean": None
        }
    ])
    for col in ["product_url", "brand_raw", "category_raw", "category_l2", "category_l3", "size_text_raw", 
                "pack_count", "variant_name_clean", "shade", "color", "fragrance", "model", 
                "refill_status", "bundle_status", "sku", "barcode", "gtin", "ean", "image_url",
                "promo_type", "promo_label", "promo_text"]:
        df = df.with_columns(pl.lit(None).alias(col))
        
    config.enable_web_enrichment = False
    enriched, telemetry = enrich_missing_data(df)
    
    r2 = enriched.filter(pl.col("record_id") == "r2").to_dicts()[0]
    assert r2["category_l1"] == "SKINCARE"
    assert r2["size_value"] == 50
    assert r2["size_unit"] == "ml"
    assert r2["brand_clean"] == "BrandA"
    assert "INTERNAL_EXACT" in r2["enrichment_method_summary"]
    assert "PARTIALLY_ENRICHED" == r2["enrichment_status"]

def test_conflicting_candidates():
    df = pl.DataFrame([
        {
            "record_id": "r1", "platform": "P1", "cross_market_product_id": "c1", "match_status": "EXACT", "category_l1": "SKINCARE"
        },
        {
            "record_id": "r3", "platform": "P3", "cross_market_product_id": "c1", "match_status": "EXACT", "category_l1": "MAKEUP"
        },
        {
            "record_id": "r2", "platform": "P2", "cross_market_product_id": "c1", "match_status": "EXACT", "category_l1": None
        }
    ])
    for col in ["source_product_id", "product_url", "brand_raw", "category_raw", "category_l2", "category_l3", "size_text_raw", 
                "size_value", "size_unit", "pack_count", "variant_name_clean", "shade", "color", "fragrance", "model", 
                "refill_status", "bundle_status", "sku", "barcode", "gtin", "ean", "image_url", "brand_clean",
                "promo_type", "promo_label", "promo_text"]:
        df = df.with_columns(pl.lit(None).alias(col))
        
    config.enable_web_enrichment = False
    enriched, telemetry = enrich_missing_data(df)
    r2 = enriched.filter(pl.col("record_id") == "r2").to_dicts()[0]
    assert r2["category_l1"] is None
    assert r2["enrichment_conflict"] == True
    assert "CONFLICT" == r2["enrichment_status"]

def test_web_disabled_means_no_network_call(monkeypatch):
    import requests
    def mock_get(*args, **kwargs):
        raise RuntimeError("Network call made!")
    monkeypatch.setattr(requests, "get", mock_get)
    
    df = pl.DataFrame([{"record_id": "r1", "product_url": "http://example.com"}])
    for col in ["cross_market_product_id", "platform", "source_product_id", "match_status", "brand_clean", "category_l1"]:
        df = df.with_columns(pl.lit(None).alias(col))
        
    # ensure other cols
    for col in ["brand_raw", "category_raw", "category_l2", "category_l3", "size_text_raw", 
                "size_value", "size_unit", "pack_count", "variant_name_clean", "shade", "color", "fragrance", "model", 
                "refill_status", "bundle_status", "sku", "barcode", "gtin", "ean", "image_url",
                "promo_type", "promo_label", "promo_text"]:
        df = df.with_columns(pl.lit(None).alias(col))

    config.enable_web_enrichment = False
    enriched, telemetry = enrich_missing_data(df)
    assert enriched.to_dicts()[0]["enrichment_status"] == "NO_ENRICHMENT_APPLIED"

def test_web_cache_usage(tmp_path):
    import json
    import hashlib
    url = "http://example.com/prod"
    url_hash = hashlib.md5(url.encode('utf-8')).hexdigest()
    cache_dir = tmp_path
    cache_file = cache_dir / f"{url_hash}.json"
    with open(cache_file, "w") as f:
        json.dump({"url": url, "text": "<title>Skincare Serum</title>"}, f)
    
    data, status = fetch_url(url, cache_dir)
    assert status == "CACHE_HIT"
    assert data["text"] == "<title>Skincare Serum</title>"

def test_invalid_category_rejection():
    res = map_category("cs@beauty.com", "P1", [])
    assert res.get("category_mapping_rule") == "INVALID_PATTERN"

def test_strict_size_unit_parsing():
    res = parse_size_and_pack("50 dark")
    assert res["size_parse_status"] == "FAILED"
    
    res = parse_size_and_pack("50 ml")
    assert res["size_value"] == 50.0
    assert res["size_unit"] == "ml"
    
    res = parse_size_and_pack("10 sheets")
    assert res["package_count"] == 10
    assert res["package_unit"] == "sheets"

def test_extreme_price_ratio_review():
    df = pl.DataFrame([
        {"record_id": "r1", "platform": "P1", "cross_market_product_id": "c1", "effective_price_min": 75000, "market_comparison_eligible": True, "discount_percent_computed": 0, "exclusion_reason": None, "match_status": "EXACT"},
        {"record_id": "r2", "platform": "P2", "cross_market_product_id": "c1", "effective_price_min": 665000, "market_comparison_eligible": True, "discount_percent_computed": 0, "exclusion_reason": None, "match_status": "EXACT"},
    ])
    df = calculate_market_metrics(df)
    r1 = df.filter(pl.col("record_id") == "r1").to_dicts()[0]
    r2 = df.filter(pl.col("record_id") == "r2").to_dicts()[0]
    assert r1["exclusion_reason"] == "EXTREME_PRICE_GAP"
    assert r1["market_comparison_eligible"] == False
    assert r1["comparison_status"] == "REVIEW_REQUIRED"
    assert r1["match_status"] == "EXACT"

def test_separate_logs():
    logger = setup_logger("test_pytest_log")
    # By default in pytest, sys.argv has pytest, so we expect logs to go to logs/tests
    # Just asserting the handler path
    import logging
    from logging.handlers import RotatingFileHandler
    handler = [h for h in logger.handlers if isinstance(h, RotatingFileHandler)][0]
    assert "pytest_" in handler.baseFilename
    assert "logs\\tests" in handler.baseFilename or "logs/tests" in handler.baseFilename

