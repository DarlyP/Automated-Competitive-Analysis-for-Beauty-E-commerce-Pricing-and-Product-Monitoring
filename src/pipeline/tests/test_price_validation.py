import polars as pl
from src.price_validation import standardize_prices

def test_price_validation_anomaly():
    df = pl.DataFrame({
        "sale_price_source": [10.0, 100000.0, 50000.0],
        "normal_price_source": [10.0, 100000.0, 40000.0], # Sale > normal
    }).lazy()
    
    res = standardize_prices(df, "normal_price_source", "sale_price_source").collect()
    
    assert res["price_quality_flag_final"][0] == "PLACEHOLDER_PRICE"
    assert res["price_quality_flag_final"][1] == "VALID"
    assert res["price_quality_flag_final"][2] == "SALE_GREATER_THAN_NORMAL"
