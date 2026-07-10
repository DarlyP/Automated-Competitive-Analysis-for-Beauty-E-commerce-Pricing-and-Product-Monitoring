import pytest
import polars as pl
from unittest.mock import patch
from src.enrichment.cross_source_lookup import enrich_missing_data

@patch("src.enrichment.cross_source_lookup.fetch_url")
def test_web_thresholding(mock_fetch_url):
    # Mock fetch_url to return a mock HTML page
    mock_fetch_url.return_value = ({"text": "<title>Skin Care Serum</title>"}, "FETCHED")
    
    df = pl.DataFrame({
        "record_id": ["1", "2"],
        "platform": ["A", "B"],
        "product_name_raw": ["A", "B"],
        "category_l1": [None, None], # missing
        "category_raw": ["A", "B"],
        "brand_clean": ["A", "B"],
        "product_core_name": ["A", "B"],
        "size_value": [10.0, 10.0],
        "product_url": ["http://a.com", "http://b.com"],
        "is_promo": [False, False]
    })
    
    # Run enrichment.
    with patch("src.enrichment.cross_source_lookup.config.enable_web_enrichment", True):
        res, telemetry = enrich_missing_data(df)
        
    res_list = res.to_dicts()
    
    # Because 'Skin Care Serum' triggers 'SKINCARE' with confidence 0.85
    # it is < 0.95, so it should NOT auto-accept.
    assert res_list[0]["category_l1"] is None
    assert telemetry["web_candidates_found"] == 2
    assert telemetry["web_values_applied"] == 0
