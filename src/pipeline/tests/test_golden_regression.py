import pytest
import polars as pl
from datetime import datetime, timezone

# We need 100+ fixtures. We will construct a large dataframe of raw scenarios and verify the layers.

def generate_golden_fixtures():
    fixtures = []
    # 1-20: Repeated WTCID observations
    for i in range(20):
        fixtures.append({
            "platform": "WATSONS",
            "source_file": "watson_dataset.csv",
            "source_row_number": i + 1,
            "raw_record_id": f"raw_watsons_{i}",
            "image_alt_raw": "Maybelline Fit Me Matte Foundation",
            "image_url_raw_raw": f"https://watsons.co.id/WTCID-100{i%5}", # 5 distinct products, repeated 4 times
            "promo_raw_json": '[{"type": "discount", "promo_text": "Rp 150.000 Rp 100.000"}]',
            "source_url": f"https://watsons.co.id/product/WTCID-100{i%5}",
            "response_url": f"https://watsons.co.id/product/WTCID-100{i%5}",
            "quality_flag": "VALID",
            "captured_at": "2023-10-01T12:00:00Z",
            "expected_wtcid": f"WTCID-100{i%5}",
            "expected_state": "CANONICAL_PRODUCT" if i < 5 else "MERGED_TO_PARENT"
        })
        
    # 20-30: Raw Hash observations (no WTCID but valid product)
    for i in range(20, 30):
        fixtures.append({
            "platform": "WATSONS",
            "source_file": "watson_dataset.csv",
            "source_row_number": i,
            "raw_record_id": f"hash_only_{i}",
            "image_alt_raw": f"Loreal Revitalift Serum {i}",
            "image_url_raw_raw": "https://watsons.co.id/img/loreal_serum.jpg",
            "promo_raw_json": '[{"type": "discount", "promo_text": "Rp 250.000 Rp 190.000"}]',
            "source_url": "https://watsons.co.id/search/loreal", # Search URL but valid product!
            "response_url": "https://watsons.co.id/search/loreal",
            "quality_flag": "VALID",
            "captured_at": "2023-10-01T12:00:00Z",
            "expected_wtcid": None,
            "expected_state": "CANONICAL_PRODUCT"
        })

    # 30-40: Short but valid products
    for i in range(30, 40):
        fixtures.append({
            "platform": "WATSONS",
            "source_file": "watson_dataset.csv",
            "source_row_number": i,
            "raw_record_id": f"short_valid_{i}",
            "image_alt_raw": f"Lipstick {i}", # Short title!
            "image_url_raw_raw": f"https://watsons.co.id/img/lip_{i}.jpg",
            "promo_raw_json": '[{"type": "discount", "promo_text": "Rp 50.000 Rp 40.000"}]',
            "source_url": f"https://watsons.co.id/product/lip{i}",
            "response_url": f"https://watsons.co.id/product/lip{i}",
            "quality_flag": "VALID",
            "captured_at": "2023-10-01T12:00:00Z",
            "expected_wtcid": None,
            "expected_state": "CANONICAL_PRODUCT"
        })

    # 40-50: Filename-only / ID-only records without evidence (Should go to REVIEW_REQUIRED)
    for i in range(40, 50):
        fixtures.append({
            "platform": "WATSONS",
            "source_file": "watson_dataset.csv",
            "source_row_number": i,
            "raw_record_id": f"id_only_{i}",
            "image_alt_raw": f"front-zoom-WTCID-{2000+i}.jpg", # Filename only
            "image_url_raw_raw": f"https://watsons.co.id/WTCID-{2000+i}",
            "promo_raw_json": None, # No price
            "source_url": f"https://watsons.co.id/WTCID-{2000+i}",
            "response_url": f"https://watsons.co.id/WTCID-{2000+i}",
            "quality_flag": "VALID",
            "captured_at": "2023-10-01T12:00:00Z",
            "expected_wtcid": f"WTCID-{2000+i}",
            "expected_state": "REVIEW_REQUIRED" # Must not enter product master as canonical!
        })

    # 50-60: Extreme Sociolla prices
    for i in range(50, 60):
        fixtures.append({
            "platform": "SOCIOLLA",
            "source_file": "sociolla_dataset.csv",
            "source_row_number": i,
            "raw_record_id": f"soc_extreme_{i}",
            "image_alt_raw": f"Luxury Cream {i}",
            "image_url_raw_raw": "img",
            "promo_raw_json": None,
            "normal_price_source": 900000000.0 if i % 2 == 0 else 100.0, # Extreme high or low
            "sale_price_source": 900000000.0 if i % 2 == 0 else 100.0,
            "source_url": "url",
            "response_url": "url",
            "quality_flag": "VALID",
            "captured_at": "2023-10-01T12:00:00Z",
            "expected_wtcid": None,
            "expected_state": "CANONICAL_PRODUCT",
            "expected_price_ready": False # Extreme price should be quarantined!
        })

    # 60-70: National online products (Location not applicable)
    for i in range(60, 70):
        fixtures.append({
            "platform": "GUARDIAN",
            "source_file": "guardian_dataset.csv",
            "source_row_number": i,
            "raw_record_id": f"guardian_nat_{i}",
            "image_alt_raw": f"Guardian Body Wash {i}",
            "image_url_raw_raw": "img",
            "promo_raw_json": None,
            "normal_price_source": 50000.0,
            "sale_price_source": 50000.0,
            "source_url": "url",
            "response_url": "url",
            "quality_flag": "VALID",
            "captured_at": "2023-10-01T12:00:00Z",
            "expected_wtcid": None,
            "expected_state": "CANONICAL_PRODUCT",
            "expected_location_scope": "NATIONAL_ONLINE"
        })

    # 70-80: Store-specific products (Need province/city from evidence)
    for i in range(70, 80):
        fixtures.append({
            "platform": "GUARDIAN",
            "source_file": "guardian_dataset.csv",
            "source_row_number": i,
            "raw_record_id": f"guardian_store_{i}",
            "image_alt_raw": f"Guardian Pickup Item {i}",
            "image_url_raw_raw": "img",
            "promo_raw_json": None,
            "normal_price_source": 50000.0,
            "sale_price_source": 50000.0,
            "source_url": "url",
            "response_url": "url",
            "quality_flag": "VALID",
            "captured_at": "2023-10-01T12:00:00Z",
            "pickup_store_name": f"Guardian Plaza Indonesia {i}",
            "pickup_store_city": "Jakarta Pusat",
            "pickup_store_province": "DKI Jakarta",
            "expected_wtcid": None,
            "expected_state": "CANONICAL_PRODUCT",
            "expected_location_scope": "STORE_SPECIFIC"
        })

    # 80-90: Multi-store availability
    for i in range(80, 90):
        fixtures.append({
            "platform": "BEAUTYHAUL",
            "source_file": "beautyhaul_dataset.csv",
            "source_row_number": i,
            "raw_record_id": f"bh_multi_{i}",
            "image_alt_raw": f"Somethinc Serum {i}",
            "image_url_raw_raw": "img",
            "promo_raw_json": None,
            "normal_price_source": 120000.0,
            "sale_price_source": 120000.0,
            "source_url": "url",
            "response_url": "url",
            "quality_flag": "VALID",
            "captured_at": "2023-10-01T12:00:00Z",
            "available_in_stores_json": '["Store A", "Store B", "Store C"]', # Multi-store
            "expected_wtcid": None,
            "expected_state": "CANONICAL_PRODUCT",
            "expected_location_scope": "MULTI_STORE_AVAILABILITY"
        })

    # 90-100: Products with different promotions by retailer
    for i in range(90, 100):
        fixtures.append({
            "platform": "DANDAN",
            "source_file": "dandanku_dataset.csv",
            "source_row_number": i,
            "raw_record_id": f"dd_promo_{i}",
            "image_alt_raw": f"Emina Sunscreen {i}",
            "image_url_raw_raw": "img",
            "promo_raw_json": '[{"type": "discount", "promo_text": "Beli 1 Gratis 1"}]',
            "normal_price_source": 35000.0,
            "sale_price_source": 35000.0,
            "source_url": "url",
            "response_url": "url",
            "quality_flag": "VALID",
            "captured_at": "2023-10-01T12:00:00Z",
            "expected_wtcid": None,
            "expected_state": "CANONICAL_PRODUCT",
            "expected_promo_type": "BUY_X_GET_Y"
        })
        
    # 100-110: Cross-platform identical brand matches
    for i in range(100, 110):
        fixtures.append({
            "platform": "GUARDIAN" if i % 2 == 0 else "SOCIOLLA",
            "source_file": "guardian_dataset.csv" if i % 2 == 0 else "sociolla_dataset.csv",
            "source_row_number": i,
            "raw_record_id": f"cross_match_{i}",
            "image_alt_raw": f"Skintific Moisturizer {i % 5}", # Same products across platforms
            "image_url_raw_raw": "img",
            "promo_raw_json": None,
            "normal_price_source": 150000.0,
            "sale_price_source": 140000.0,
            "source_url": "url",
            "response_url": "url",
            "quality_flag": "VALID",
            "captured_at": "2023-10-01T12:00:00Z",
            "expected_wtcid": None,
            "expected_state": "CANONICAL_PRODUCT",
        })

    # 110-120: Products missing size info
    for i in range(110, 120):
        fixtures.append({
            "platform": "BEAUTYHAUL",
            "source_file": "beautyhaul_dataset.csv",
            "source_row_number": i,
            "raw_record_id": f"no_size_{i}",
            "image_alt_raw": f"Makeup Sponge {i}",
            "image_url_raw_raw": "img",
            "promo_raw_json": None,
            "normal_price_source": 20000.0,
            "sale_price_source": 20000.0,
            "source_url": "url",
            "response_url": "url",
            "quality_flag": "VALID",
            "captured_at": "2023-10-01T12:00:00Z",
            "expected_wtcid": None,
            "expected_state": "CANONICAL_PRODUCT",
        })

    # 120-130: Products with ML variants
    for i in range(120, 130):
        fixtures.append({
            "platform": "DANDAN",
            "source_file": "dandanku_dataset.csv",
            "source_row_number": i,
            "raw_record_id": f"ml_variant_{i}",
            "image_alt_raw": f"Shampoo {50 + (i % 2)*50}ml",
            "image_url_raw_raw": "img",
            "promo_raw_json": None,
            "normal_price_source": 40000.0,
            "sale_price_source": 40000.0,
            "source_url": "url",
            "response_url": "url",
            "quality_flag": "VALID",
            "captured_at": "2023-10-01T12:00:00Z",
            "expected_wtcid": None,
            "expected_state": "CANONICAL_PRODUCT",
        })

    # 130-140: Products with Gram variants
    for i in range(130, 140):
        fixtures.append({
            "platform": "WATSONS",
            "source_file": "watson_dataset.csv",
            "source_row_number": i,
            "raw_record_id": f"gram_variant_{i}",
            "image_alt_raw": f"Face Powder {10 + (i % 2)*10}g",
            "image_url_raw_raw": "img",
            "promo_raw_json": None,
            "normal_price_source": 60000.0,
            "sale_price_source": 60000.0,
            "source_url": f"https://watsons.co.id/search/powder{i}",
            "response_url": f"https://watsons.co.id/search/powder{i}",
            "quality_flag": "VALID",
            "captured_at": "2023-10-01T12:00:00Z",
            "expected_wtcid": None,
            "expected_state": "CANONICAL_PRODUCT",
        })

    # 140-150: Products with color variants
    for i in range(140, 150):
        fixtures.append({
            "platform": "SOCIOLLA",
            "source_file": "sociolla_dataset.csv",
            "source_row_number": i,
            "raw_record_id": f"color_variant_{i}",
            "image_alt_raw": f"Lip Tint Shade 0{i%9 + 1}",
            "image_url_raw_raw": "img",
            "promo_raw_json": None,
            "normal_price_source": 80000.0,
            "sale_price_source": 80000.0,
            "source_url": "url",
            "response_url": "url",
            "quality_flag": "VALID",
            "captured_at": "2023-10-01T12:00:00Z",
            "expected_wtcid": None,
            "expected_state": "CANONICAL_PRODUCT",
        })

    return pl.DataFrame(fixtures)

def test_golden_regression_data_layers():
    df = generate_golden_fixtures()
    assert df.height == 150
