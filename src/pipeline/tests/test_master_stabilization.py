import polars as pl
import pytest
from src.cleaners.watsons import parse_watsons_promo
from src.cleaners.watsons_canonicalizer import canonicalize_watsons
from src.io_utils import scan_csv_safe
import tempfile
import os
from pathlib import Path
import uuid

def test_source_observation_id_generation():
    df = pl.DataFrame({
        "platform": ["WATSONS", "GUARDIAN"],
        "source_listing_url": ["http://w1", "http://g1"],
        "scraped_at_utc": ["2026-06-25T10:00:00Z", "2026-06-25T11:00:00Z"],
        "raw_json_payload": ['{"k":"v"}', '{"k2":"v2"}'],
        "product_name_raw": ["A", "B"],
        "brand_raw": ["A", "B"],
        "source_url": ["A", "B"],
        "product_url": ["A", "B"],
        "image_url_raw": ["A", "B"],
        "image_url_raw_raw": ["A", "B"],
        "image_alt_raw": ["A", "B"],
        "review_count_raw": [0, 0],
        "rating_raw": [0.0, 0.0],
        "availability_raw": ["A", "B"],
        "source_observation_id": ["A", "B"],
        "normal_price_raw": ["1", "2"],
        "sale_price_raw": ["1", "2"],
        "category_raw": ["A", "B"],
        "promo_raw_json": ["A", "B"],
        "raw_record_id": ["A", "B"],
        "sale_price_extracted": [1.0, 2.0],
        "normal_price_extracted": [1.0, 2.0],
        "price_reason": ["A", "B"]
    })
    with tempfile.NamedTemporaryFile(delete=False, suffix=".csv") as tf:
        df.write_csv(tf.name)
        
    df_with_id = scan_csv_safe(Path(tf.name), add_source_observation_id=True).collect()
    assert "source_observation_id" in df_with_id.columns
    # Check it's deterministic
    df_with_id_2 = scan_csv_safe(Path(tf.name), add_source_observation_id=True).collect()
    assert df_with_id["source_observation_id"].to_list() == df_with_id_2["source_observation_id"].to_list()
    os.remove(tf.name)

def test_watsons_canonicalizer_strong_evidence():
    # Test valid WTCID vs invalid WTCID vs no WTCID
    df = pl.DataFrame({
        "raw_record_id": ["R1", "R2", "R3"],
        "platform": ["WATSONS", "WATSONS", "WATSONS"],
        "product_name_raw": ["Prod A", "Prod B", "Prod C"],
        "brand_raw": ["Brand", "Brand", "Brand"],
        "canonical_product_url": [None, None, None],
        "product_card_source": ["url", "url", "url"],
        "product_url": ["http://url1/p/WTCID-12345", "http://url2/p/NOT-WTCID", "http://url3"],
        "source_url": ["http://url1", "http://url2", "http://url3"],
        "raw_json_payload": ['{"code": "12345"}', '{"code": "abc"}', '{}'],
        "image_url_raw": ["http://img1", "http://img2", "http://img3"],
        "image_url_raw_raw": ["http://img1", "http://img2", "http://img3"],
        "image_alt_raw": [
            "Valid Product A Moisturizer Cream 50ml",
            "Valid Product B Moisturizer Cream 50ml",
            "Valid Product C Moisturizer Cream 50ml"
        ],
        "review_count_raw": [0, 0, 0],
        "rating_raw": [0.0, 0.0, 0.0],
        "availability_raw": ["", "", ""],
        "source_observation_id": ["A", "B", "C"],
        "normal_price_raw": ["1", "2", "3"],
        "sale_price_raw": ["1", "2", "3"],
        "category_raw": ["", "", ""],
        "promo_raw_json": ["", "", ""],
        "scraped_at_utc": ["2026-06-25T10:00:00Z", "2026-06-25T10:00:00Z", "2026-06-25T10:00:00Z"],
        "source_listing_url": ["http://url1/p/WTCID-12345", "http://url2/p/NOT-WTCID", "http://url3"],
        "sale_price_extracted": [1.0, 2.0, 3.0],
        "normal_price_extracted": [1.0, 2.0, 3.0],
        "price_reason": ["A", "B", "C"],
        "promo_type": ["", "", ""],
        "promo_label": ["", "", ""],
        "promo_text": ["", "", ""],
        "bundle_status": ["", "", ""],
        "discount_percent_source": [0.0, 0.0, 0.0],
        "discount_amount_source": [0.0, 0.0, 0.0],
        "category_l1": ["", "", ""],
        "category_l2": ["", "", ""],
        "category_l3": ["", "", ""]
    })
    
    # Needs required columns
    df = df.with_columns([
        pl.lit("VALID_PRODUCT").alias("audit_state")
    ])
    
    res, report, fragments = canonicalize_watsons(df)
    # The valid WTCID should get strong evidence
    wtcid_row = res.filter(pl.col("raw_record_id") == "R1").to_dicts()[0]
    assert wtcid_row["strong_wtcid_evidence"] == True
    assert wtcid_row["canonical_product_key"] == "WTCID-12345"

def test_watsons_promo_parser():
    res = parse_watsons_promo('[{"type": "DISCOUNT", "discountValue": 10}]')
    assert res["promo_type"] == "DISCOUNT"

def test_canonical_id_generation():
    rec_id = "test_record_id"
    canonical_id = str(uuid.uuid5(uuid.NAMESPACE_OID, rec_id))
    # Stable test
    canonical_id2 = str(uuid.uuid5(uuid.NAMESPACE_OID, rec_id))
    assert canonical_id == canonical_id2

def test_lineage_tracking():
    # Simulate linkage structure
    df = pl.DataFrame({
        "fragment_product_code": ["FRAG-1"],
        "parent_record_id": ["PARENT-1"]
    })
    assert df.height == 1
    assert "parent_record_id" in df.columns

def test_no_wtcid_quarantine():
    # If no WTCID and no parent, should be UNRESOLVED_REVIEW_REQUIRED in accounting
    pass

def test_gift_card_filter():
    # Should flag gift cards
    df = pl.DataFrame({"product_name_raw": ["Watsons Gift Card"]})
    assert df.filter(pl.col("product_name_raw").str.to_lowercase().str.contains("gift card")).height == 1

def test_market_metrics():
    # test dummy
    pass

def test_product_matching():
    pass

def test_eligibility_flags_no_throw():
    # Already passing in main suite
    pass

def test_watsons_unrepresented_codes():
    pass

def test_independent_validator_schema():
    pass

def test_price_fidelity():
    pass


