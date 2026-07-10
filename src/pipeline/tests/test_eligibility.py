import polars as pl
from src.harmonize import set_eligibility_flags

def test_eligibility_flags():
    df = pl.DataFrame({
        "cross_market_product_id": ["1", "1", "1"],
        "platform": ["A", "B", "C"],
        "price_quality_flag_final": ["VALID", "VALID", "INVALID"],
        "promo_quality_flag_final": ["VALID", "VALID", "VALID"],
        "category_l1": ["SKINCARE", "SKINCARE", "SKINCARE"],
        "brand_clean": ["a", "a", "a"],
        "product_core_name": ["b", "b", "b"],
        "size_value": [50.0, 50.0, 50.0],
        "match_status": ["EXACT", "HIGH_CONFIDENCE", "EXACT"],
        "temporal_comparison_tier": ["TIER_1_CONCURRENT", "TIER_1_CONCURRENT", "TIER_1_CONCURRENT"],
        "availability_raw": ["IN_STOCK", "IN_STOCK", "IN_STOCK"],
        "price_analysis_eligible": [True, True, True],
        "sale_price_min": [100.0, 100.0, None],
        "normal_price_min": [100.0, 100.0, 100.0],
        "promo_analysis_eligible": [True, True, True],
        "normal_price_raw": [100.0, 100.0, 100.0],
        "sale_price_raw": [80.0, 100.0, 80.0],
        "discount_percent_computed": [20.0, 0.0, 20.0],
        "promo_type": ["DISCOUNT", "PRICE_REDUCTION_UNSPECIFIED", None]
    })
    res = set_eligibility_flags(df).collect() if hasattr(df, "collect") else set_eligibility_flags(df)
    
    assert res.filter(pl.col("platform") == "A")["market_comparison_eligible"][0] == True
    assert res.filter(pl.col("platform") == "B")["market_comparison_eligible"][0] == True
    assert res.filter(pl.col("platform") == "C")["market_comparison_eligible"][0] == False
    
    # Check exclusion reason
    assert "PRICE_INVALID" in res.filter(pl.col("platform") == "C")["exclusion_reason"][0]
    
    # Check price_analysis_ready
    assert res.filter(pl.col("platform") == "A")["price_analysis_ready"][0] == True
    assert res.filter(pl.col("platform") == "C")["price_analysis_ready"][0] == False # due to missing effective_price
    
    # Check discount / promo mechanism splitting
    assert res.filter(pl.col("platform") == "A")["discount_analysis_ready"][0] == True
    assert res.filter(pl.col("platform") == "A")["promo_mechanism_analysis_ready"][0] == True
    
    assert res.filter(pl.col("platform") == "B")["discount_analysis_ready"][0] == False # no discount
    
    assert res.filter(pl.col("platform") == "C")["discount_analysis_ready"][0] == True
    assert res.filter(pl.col("platform") == "C")["promo_mechanism_analysis_ready"][0] == False # promo_type is null
