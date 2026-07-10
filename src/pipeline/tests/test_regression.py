import pytest
import polars as pl
from src.product_matching import generate_product_ids
from src.taxonomy import map_category
from src.harmonize import set_eligibility_flags

def test_mixed_null_string_matching():
    df = pl.DataFrame([
        {"record_id": "1", "brand_clean": "b", "product_core_name": "p", "variant_name_clean": None, "size_value": 50.0, "size_unit": "ml", "pack_count": 1, "sku": None, "platform": "A", "category_l1": "SKINCARE"},
        {"record_id": "2", "brand_clean": "b", "product_core_name": "p", "variant_name_clean": "shade 1", "size_value": 50.0, "size_unit": "ml", "pack_count": 1, "sku": None, "platform": "B", "category_l1": "SKINCARE"},
    ]).lazy()
    res = generate_product_ids(df).collect()
    assert res.height == 2

def test_invalid_category_rejected():
    res = map_category("cs@sociolla.com > ID", "SOCIOLLA", [])
    assert res["category_l1"] == "UNKNOWN"

def test_row_count_and_unique_record_id():
    df = pl.DataFrame([
        {"record_id": "1", "brand_clean": "b", "product_core_name": "p", "variant_name_clean": "v", "size_value": 50.0, "size_unit": "ml", "pack_count": 1, "sku": None, "platform": "A", "category_l1": "SKINCARE"},
        {"record_id": "2", "brand_clean": "b", "product_core_name": "p", "variant_name_clean": "v", "size_value": 50.0, "size_unit": "ml", "pack_count": 1, "sku": None, "platform": "B", "category_l1": "SKINCARE"},
    ]).lazy()
    res = generate_product_ids(df).collect()
    assert res.height == 2
    assert res["record_id"].n_unique() == 2

def test_single_platform_not_exact():
    df = pl.DataFrame([
        {"record_id": "1", "brand_clean": "b", "product_core_name": "p", "variant_name_clean": "v", "size_value": 50.0, "size_unit": "ml", "pack_count": 1, "sku": None, "platform": "A", "category_l1": "SKINCARE"},
        {"record_id": "2", "brand_clean": "b", "product_core_name": "p", "variant_name_clean": "v", "size_value": 50.0, "size_unit": "ml", "pack_count": 1, "sku": None, "platform": "A", "category_l1": "SKINCARE"},
    ]).lazy()
    res = generate_product_ids(df).collect()
    # Should be SINGLETON because they are on the same platform
    assert res["match_status"].to_list() == ["SINGLETON", "SINGLETON"]

def test_size_shade_not_combined():
    df = pl.DataFrame([
        {"record_id": "1", "brand_clean": "b", "product_core_name": "p", "variant_name_clean": "shade a", "size_value": 50.0, "size_unit": "ml", "pack_count": 1, "sku": None, "platform": "A", "category_l1": "SKINCARE"},
        {"record_id": "2", "brand_clean": "b", "product_core_name": "p", "variant_name_clean": "shade b", "size_value": 50.0, "size_unit": "ml", "pack_count": 1, "sku": None, "platform": "B", "category_l1": "SKINCARE"},
        {"record_id": "3", "brand_clean": "b", "product_core_name": "p", "variant_name_clean": "shade a", "size_value": 100.0, "size_unit": "ml", "pack_count": 1, "sku": None, "platform": "B", "category_l1": "SKINCARE"},
    ]).lazy()
    res = generate_product_ids(df).collect()
    # 1 and 2 differ by keyword. 1 and 3 differ by size. So all singletons.
    assert all(x == "SINGLETON" for x in res["match_status"].to_list())

def test_eligible_comparison_two_retailers():
    df = pl.DataFrame({
        "cross_market_product_id": ["A", "A", "B"],
        "platform": ["P1", "P2", "P1"],
        "price_quality_flag_final": ["VALID", "VALID", "VALID"],
        "promo_quality_flag_final": ["VALID", "VALID", "VALID"],
        "category_l1": ["SKINCARE", "SKINCARE", "SKINCARE"],
        "brand_clean": ["a", "a", "a"],
        "product_core_name": ["b", "b", "b"],
        "size_value": [50.0, 50.0, 50.0],
        "match_status": ["EXACT", "EXACT", "SINGLETON"],
        "temporal_comparison_tier": ["TIER_1", "TIER_1", "TIER_1"],
        "availability_raw": ["IN_STOCK", "IN_STOCK", "IN_STOCK"],
        "price_analysis_eligible": [True, True, True],
        "sale_price_min": [80.0, 100.0, 80.0],
        "normal_price_min": [100.0, 100.0, 100.0],
        "normal_price_raw": [100.0, 100.0, 100.0],
        "sale_price_raw": [80.0, 100.0, 80.0],
        "promo_analysis_eligible": [True, True, True],
        "discount_percent_computed": [20.0, 0.0, 20.0],
        "promo_type": ["DISCOUNT", "PRICE_REDUCTION_UNSPECIFIED", None]
    })
    res = set_eligibility_flags(df)
    assert res.filter(pl.col("cross_market_product_id") == "A")["market_comparison_eligible"][0] == True
    assert res.filter(pl.col("cross_market_product_id") == "B")["market_comparison_eligible"][0] == False

def test_matching_output_contains_only_scalar_fields():
    df = pl.DataFrame([
        {"record_id": "36044d15eec15798", "brand_clean": "b", "product_core_name": "p", "variant_name_clean": "v", "size_value": 50.0, "size_unit": "ml", "pack_count": 1, "sku": None, "platform": "A", "category_l1": "SKINCARE"},
    ]).lazy()
    result = generate_product_ids(df).collect()

    scalar_fields = [
        "record_id",
        "product_family_id",
        "cross_market_product_id",
        "match_status",
        "match_method",
    ]

    for field in scalar_fields:
        assert not isinstance(result[field][0], list)
        
    assert result["record_id"][0] == "36044d15eec15798"

def test_price_reduction_unspecified():
    from src.price_validation import standardize_prices
    df = pl.DataFrame([
        {"normal_price": 150.0, "sale_price": 120.0, "promo_type": None},
        {"normal_price": 150.0, "sale_price": 120.0, "promo_type": "PERCENT_DISCOUNT"},
        {"normal_price": 150.0, "sale_price": 150.0, "promo_type": None}
    ]).lazy()
    
    res = standardize_prices(df, "normal_price", "sale_price").collect()
    assert res["promo_type"][0] == "PRICE_REDUCTION_UNSPECIFIED"
    assert res["promo_type"][1] == "PERCENT_DISCOUNT"
    assert res["promo_type"][2] is None
