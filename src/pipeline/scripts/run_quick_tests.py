"""Minimal test runner that writes results to a file."""
import sys
import os

# Change to project root
os.chdir(os.path.dirname(os.path.abspath(__file__)))

results = []

def run_test(name, func):
    try:
        func()
        results.append(f"PASS: {name}")
    except Exception as e:
        results.append(f"FAIL: {name} -> {type(e).__name__}: {e}")

# --- Test 1: Eligibility flags ---
def t1():
    import polars as pl
    from src.harmonize import set_eligibility_flags
    df = pl.DataFrame({
        "cross_market_product_id": ["1", "1", "1"],
        "platform": ["A", "B", "C"],
        "price_analysis_eligible": [True, True, False],
        "match_status": ["EXACT", "HIGH_CONFIDENCE", "EXACT"],
        "temporal_comparison_tier": ["TIER_1_CONCURRENT", "TIER_1_CONCURRENT", "TIER_1_CONCURRENT"],
        "availability_raw": ["IN_STOCK", "IN_STOCK", "IN_STOCK"]
    })
    res = set_eligibility_flags(df)
    assert res.filter(pl.col("platform") == "A")["market_comparison_eligible"][0] == True
    assert res.filter(pl.col("platform") == "B")["market_comparison_eligible"][0] == True
    assert res.filter(pl.col("platform") == "C")["market_comparison_eligible"][0] == False
    assert "PRICE_INVALID" in res.filter(pl.col("platform") == "C")["exclusion_reason"][0]
run_test("test_eligibility_flags", t1)

# --- Test 2: Product matching assigns correct statuses ---
def t2():
    import polars as pl
    from src.product_matching import generate_product_ids
    df = pl.DataFrame([
        {"record_id": "1", "platform": "PLATFORM_A", "brand_clean": "brand_a", "product_core_name": "cream", "variant_name_clean": "version a", "size_value": 50.0, "size_unit": "ml", "pack_count": 1, "sku": "123", "category_l1": "SKINCARE"},
        {"record_id": "2", "platform": "PLATFORM_B", "brand_clean": "brand_a", "product_core_name": "cream", "variant_name_clean": "version a", "size_value": 50.0, "size_unit": "ml", "pack_count": 1, "sku": "123", "category_l1": "SKINCARE"},
    ]).lazy()
    res = generate_product_ids(df).collect()
    assert res.height == 2, f"Expected 2 rows, got {res.height}"
    assert res["match_status"].to_list() == ["EXACT", "EXACT"], f"Got {res['match_status'].to_list()}"
run_test("test_matching_assigns_correct_statuses", t2)

# --- Test 3: Singleton not exact ---
def t3():
    import polars as pl
    from src.product_matching import generate_product_ids
    df = pl.DataFrame([
        {"record_id": "1", "platform": "PLATFORM_A", "brand_clean": "brand_a", "product_core_name": "cream", "variant_name_clean": "version a", "size_value": 50.0, "size_unit": "ml", "pack_count": 1, "sku": "123", "category_l1": "SKINCARE"},
    ]).lazy()
    res = generate_product_ids(df).collect()
    assert res["match_status"][0] == "SINGLETON", f"Got {res['match_status'][0]}"
run_test("test_singleton_not_exact", t3)

# --- Test 4: Negative variants (size mismatch) ---
def t4():
    import polars as pl
    from src.product_matching import generate_product_ids
    df = pl.DataFrame([
        {"record_id": "1", "platform": "PLATFORM_A", "brand_clean": "brand_a", "product_core_name": "cream", "variant_name_clean": "version a", "size_value": 50.0, "size_unit": "ml", "pack_count": 1, "sku": None, "category_l1": "SKINCARE"},
        {"record_id": "2", "platform": "PLATFORM_B", "brand_clean": "brand_a", "product_core_name": "cream", "variant_name_clean": "version a", "size_value": 100.0, "size_unit": "ml", "pack_count": 1, "sku": None, "category_l1": "SKINCARE"},
    ]).lazy()
    res = generate_product_ids(df).collect()
    assert res["match_status"].to_list() == ["SINGLETON", "SINGLETON"], f"Got {res['match_status'].to_list()}"
run_test("test_matching_negative_variants", t4)

# --- Test 5: Size shade not combined ---
def t5():
    import polars as pl
    from src.product_matching import generate_product_ids
    df = pl.DataFrame([
        {"record_id": "1", "brand_clean": "b", "product_core_name": "p", "variant_name_clean": "shade a", "size_value": 50.0, "size_unit": "ml", "pack_count": 1, "sku": None, "platform": "A", "category_l1": "SKINCARE"},
        {"record_id": "2", "brand_clean": "b", "product_core_name": "p", "variant_name_clean": "shade b", "size_value": 50.0, "size_unit": "ml", "pack_count": 1, "sku": None, "platform": "B", "category_l1": "SKINCARE"},
        {"record_id": "3", "brand_clean": "b", "product_core_name": "p", "variant_name_clean": "shade a", "size_value": 100.0, "size_unit": "ml", "pack_count": 1, "sku": None, "platform": "B", "category_l1": "SKINCARE"},
    ]).lazy()
    res = generate_product_ids(df).collect()
    statuses = res["match_status"].to_list()
    assert all(x == "SINGLETON" for x in statuses), f"Got {statuses}"
run_test("test_size_shade_not_combined", t5)

# --- Test 6: Eligible comparison two retailers ---
def t6():
    import polars as pl
    from src.harmonize import set_eligibility_flags
    df = pl.DataFrame({
        "cross_market_product_id": ["A", "A", "B"],
        "platform": ["P1", "P2", "P1"],
        "price_analysis_eligible": [True, True, True],
        "match_status": ["EXACT", "EXACT", "SINGLETON"],
        "temporal_comparison_tier": ["TIER_1", "TIER_1", "TIER_1"],
        "availability_raw": ["IN_STOCK", "IN_STOCK", "IN_STOCK"]
    })
    res = set_eligibility_flags(df)
    a_elig = res.filter(pl.col("cross_market_product_id") == "A")["market_comparison_eligible"][0]
    b_elig = res.filter(pl.col("cross_market_product_id") == "B")["market_comparison_eligible"][0]
    assert a_elig == True, f"A eligible: {a_elig}"
    assert b_elig == False, f"B eligible: {b_elig}"
run_test("test_eligible_comparison_two_retailers", t6)

# Write results
output = "\n".join(results)
print(output)
with open("test_results.txt", "w") as f:
    f.write(output + "\n")
