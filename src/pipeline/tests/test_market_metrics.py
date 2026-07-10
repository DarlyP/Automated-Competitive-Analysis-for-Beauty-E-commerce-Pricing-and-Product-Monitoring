import polars as pl
from src.market_metrics import calculate_market_metrics

def test_calculate_market_metrics():
    df = pl.DataFrame({
        "cross_market_product_id": ["1", "1"],
        "platform": ["A", "B"],
        "market_comparison_eligible": [True, True],
        "effective_price_min": [10.0, 20.0],
        "discount_percent_computed": [0.0, 50.0]
    })
    
    res = calculate_market_metrics(df).collect() if hasattr(df, "collect") else calculate_market_metrics(df)
    
    assert res.filter(pl.col("platform") == "A")["market_min_price"][0] == 10.0
    assert res.filter(pl.col("platform") == "A")["is_market_cheapest"][0] == True
    assert res.filter(pl.col("platform") == "B")["price_gap_to_market_min"][0] == 10.0
