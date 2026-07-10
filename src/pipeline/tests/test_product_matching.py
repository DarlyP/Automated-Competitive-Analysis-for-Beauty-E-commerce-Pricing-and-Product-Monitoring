import polars as pl
from src.product_matching import generate_product_ids

def test_matching_assigns_correct_statuses():
    df = pl.DataFrame([
        {"record_id": "1", "platform": "PLATFORM_A", "brand_clean": "brand_a", "product_core_name": "cream", "variant_name_clean": "version a", "size_value": 50.0, "size_unit": "ml", "pack_count": 1, "sku": "123", "category_l1": "SKINCARE"},
        {"record_id": "2", "platform": "PLATFORM_B", "brand_clean": "brand_a", "product_core_name": "cream", "variant_name_clean": "version a", "size_value": 50.0, "size_unit": "ml", "pack_count": 1, "sku": "123", "category_l1": "SKINCARE"},
    ]).lazy()
    res = generate_product_ids(df).collect()
    assert res.height == 2
    assert res["match_status"].to_list() == ["EXACT", "EXACT"]

def test_singleton_not_exact():
    df = pl.DataFrame([
        {"record_id": "1", "platform": "PLATFORM_A", "brand_clean": "brand_a", "product_core_name": "cream", "variant_name_clean": "version a", "size_value": 50.0, "size_unit": "ml", "pack_count": 1, "sku": "123", "category_l1": "SKINCARE"},
    ]).lazy()
    res = generate_product_ids(df).collect()
    assert res["match_status"][0] == "SINGLETON"

