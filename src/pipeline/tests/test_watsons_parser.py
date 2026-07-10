import pytest
from src.cleaners.watsons import extract_prices_from_promo_text

def test_extract_prices_from_promo_text():
    # Only one price
    s, n = extract_prices_from_promo_text("Only Rp 125.000")
    assert s == 125000.0
    assert n is None
    
    # Two prices
    s, n = extract_prices_from_promo_text("Was Rp200.000, now Rp150.000")
    assert s == 150000.0
    assert n == 200000.0
    
    # Reverse order two prices
    s, n = extract_prices_from_promo_text("Rp150.000 from Rp200.000")
    assert s == 150000.0
    assert n == 200000.0
    
    # No price
    s, n = extract_prices_from_promo_text("Buy one get one free!")
    assert s is None
    assert n is None

def test_extract_prices_edge_cases():
    s, n = extract_prices_from_promo_text(None)
    assert s is None and n is None
    
    s, n = extract_prices_from_promo_text("")
    assert s is None and n is None
    
    s, n = extract_prices_from_promo_text("teks tanpa harga")
    assert s is None and n is None
    
    s, n = extract_prices_from_promo_text("Rp99.900")
    assert s == 99900.0 and n is None
    
    s, n = extract_prices_from_promo_text("Rp99.900 dari Rp149.900")
    assert s == 99900.0 and n == 149900.0

def test_parse_watsons_promo_consistency():
    from src.cleaners.watsons import parse_watsons_promo
    import json
    
    # Test valid 2 prices
    promo_data = [{"promo_text": "Rp99.900 dari Rp149.900"}]
    res = parse_watsons_promo(json.dumps(promo_data))
    assert res["sale_price_extracted"] == 99900.0
    assert res["normal_price_extracted"] == 149900.0
    assert res["price_reason"] == "VALID_PROMO_PRICES"
    
    # Test single price
    promo_data = [{"promo_text": "Rp99.900"}]
    res = parse_watsons_promo(json.dumps(promo_data))
    assert res["sale_price_extracted"] == 99900.0
    assert res["normal_price_extracted"] is None
    assert res["price_reason"] == "SINGLE_UNLABELLED_PRICE"
