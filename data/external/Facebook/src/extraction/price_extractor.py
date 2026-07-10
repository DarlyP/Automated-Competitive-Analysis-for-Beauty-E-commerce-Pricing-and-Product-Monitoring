"""
Price Extractor – Pulls prices, discounts, and promo info from ad text.
Handles common Indonesian price formats: Rp, Rp., IDR, and raw numbers.
"""
import re
import logging
from typing import Optional

logger = logging.getLogger(__name__)

# ── price patterns (Indonesian Rupiah) ───────────────────────
_PRICE_PATTERNS = [
    # Rp 189.000 or Rp189.000 or Rp. 189.000
    re.compile(r"[Rr]p\.?\s*([\d]{1,3}(?:[.,]\d{3})+)", re.IGNORECASE),
    # IDR 189000 or IDR 189.000
    re.compile(r"IDR\s*([\d]{1,3}(?:[.,]\d{3})*)", re.IGNORECASE),
    # Plain numbers followed by "ribu" / "rb" (e.g. "99rb", "189 ribu")
    re.compile(r"(\d{1,3})\s*(?:ribu|rb)\b", re.IGNORECASE),
    # Standalone large numbers that look like prices (50000–999000)
    re.compile(r"\b(\d{2,3}[.,]?\d{3})\b"),
]

# ── discount patterns ───────────────────────────────────────
_DISCOUNT_PATTERNS = [
    # "50%", "DISKON 30%", "up to 70%"
    re.compile(r"(?:diskon|discount|sale|off|potongan|hemat)?\s*(?:up\s*to\s*)?(\d{1,2})\s*%", re.IGNORECASE),
    re.compile(r"(\d{1,2})\s*%\s*(?:off|diskon|discount|sale|potongan|hemat)", re.IGNORECASE),
]


def _normalise_price(raw: str) -> Optional[float]:
    """Convert a captured price string to a float (in IDR)."""
    cleaned = raw.replace(".", "").replace(",", "").strip()
    try:
        value = float(cleaned)
        # If it was matched by the "ribu" pattern, multiply
        if value < 1000:
            value *= 1000
        return value
    except ValueError:
        return None


def extract_prices(text: str) -> dict:
    """
    Extract pricing data from ad text.

    Returns
    -------
    dict with keys:
        price_original, price_promo, discount_percentage,
        price_currency, promo_type, promo_keywords_found
    """
    if not text:
        return _empty()

    prices_found: list[float] = []
    for pattern in _PRICE_PATTERNS:
        for m in pattern.finditer(text):
            p = _normalise_price(m.group(1))
            if p and 1_000 <= p <= 50_000_000:     # reasonable IDR range
                prices_found.append(p)

    # Deduplicate while preserving order
    prices_found = list(dict.fromkeys(prices_found))

    # Discount
    discount = None
    for pattern in _DISCOUNT_PATTERNS:
        m = pattern.search(text)
        if m:
            d = int(m.group(1))
            if 1 <= d <= 99:
                discount = d
                break

    # Promo keywords detection
    _PROMO_KW = [
        "sale", "diskon", "discount", "promo", "flash sale",
        "gratis ongkir", "free ongkir", "cashback", "bundle",
        "buy 1 get 1", "bogo", "hemat", "potongan", "voucher",
        "kupon", "special price", "harga spesial", "mega sale",
        "payday", "gajian", "free shipping",
    ]
    text_lower = text.lower()
    promo_kw_found = [kw for kw in _PROMO_KW if kw in text_lower]

    # Classify promo type
    promo_type = _classify_promo(text_lower, promo_kw_found)

    # Assign original & promo price
    price_original = None
    price_promo = None
    if len(prices_found) >= 2:
        price_original = max(prices_found[:2])
        price_promo = min(prices_found[:2])
    elif len(prices_found) == 1:
        if discount or promo_kw_found:
            price_promo = prices_found[0]
        else:
            price_original = prices_found[0]

    return {
        "price_original": price_original,
        "price_promo": price_promo,
        "discount_percentage": discount,
        "price_currency": "IDR" if (price_original or price_promo) else None,
        "promo_type": promo_type,
        "promo_keywords": ", ".join(promo_kw_found) if promo_kw_found else None,
    }


def _classify_promo(text: str, kw_found: list[str]) -> Optional[str]:
    if "flash sale" in text:
        return "flash_sale"
    if "bundle" in text:
        return "bundle"
    if "cashback" in text:
        return "cashback"
    if "buy 1 get 1" in text or "bogo" in text:
        return "bogo"
    if "gratis ongkir" in text or "free ongkir" in text or "free shipping" in text:
        return "free_shipping"
    if any(k in kw_found for k in ["sale", "diskon", "discount", "promo"]):
        return "discount"
    return None


def _empty() -> dict:
    return {
        "price_original": None,
        "price_promo": None,
        "discount_percentage": None,
        "price_currency": None,
        "promo_type": None,
        "promo_keywords": None,
    }
