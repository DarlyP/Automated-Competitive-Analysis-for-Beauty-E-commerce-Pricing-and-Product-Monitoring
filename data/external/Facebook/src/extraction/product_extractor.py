"""
Product & Brand Extractor – Identifies product names, brands, and categories
from ad text by matching against known brand lists and skincare category keywords.
"""
import re
import logging
import yaml
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)

# Load known brands & category keywords from config
_CONFIG_DIR = Path(__file__).parent.parent.parent / "config"


def _load_keywords_config() -> dict:
    kw_path = _CONFIG_DIR / "keywords.yaml"
    if kw_path.exists():
        with open(kw_path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f) or {}
    return {}


_KW_CONFIG = _load_keywords_config()
_KNOWN_BRANDS = [b.upper() for b in _KW_CONFIG.get("known_brands", [])]
_PRODUCT_CATEGORIES = _KW_CONFIG.get("product_categories", {})


def extract_product_info(text: str) -> dict:
    """
    Extract product name, brand, and category from ad text.

    Returns
    -------
    dict with keys: product_name, brand, product_category
    """
    if not text:
        return {"product_name": None, "brand": None, "product_category": None}

    brand = _detect_brand(text)
    category = _detect_category(text)
    product_name = _extract_product_name(text, brand)

    return {
        "product_name": product_name,
        "brand": brand,
        "product_category": category,
    }


def _detect_brand(text: str) -> Optional[str]:
    """Match the first known brand found in *text*."""
    text_upper = text.upper()
    for brand in _KNOWN_BRANDS:
        # Word-boundary match to avoid partial hits
        pattern = r"\b" + re.escape(brand) + r"\b"
        if re.search(pattern, text_upper):
            return brand
    return None


def _detect_category(text: str) -> Optional[str]:
    """Return the first matching skincare category."""
    text_lower = text.lower()
    for cat_name, keywords in _PRODUCT_CATEGORIES.items():
        for kw in keywords:
            if kw.lower() in text_lower:
                return cat_name
    return None


def _extract_product_name(text: str, brand: Optional[str]) -> Optional[str]:
    """
    Heuristic product-name extraction.
    Tries to find a short phrase containing the brand + a product-type word.
    Falls back to the first non-trivial line of the ad text.
    """
    if not text:
        return None

    # Split into lines / sentences
    lines = [l.strip() for l in re.split(r"[\n.!?]+", text) if l.strip()]

    # If we have a brand, look for a line that mentions it
    if brand:
        brand_lower = brand.lower()
        for line in lines:
            if brand_lower in line.lower() and len(line) < 120:
                return _clean_product_name(line)

    # Otherwise try to find a line with a category keyword
    text_lower = text.lower()
    for cat_name, keywords in _PRODUCT_CATEGORIES.items():
        for kw in keywords:
            if kw.lower() in text_lower:
                for line in lines:
                    if kw.lower() in line.lower() and len(line) < 120:
                        return _clean_product_name(line)

    # Fallback: first short-ish line
    for line in lines:
        if 5 < len(line) < 100:
            return _clean_product_name(line)

    return None


def _clean_product_name(raw: str) -> str:
    """Strip common noise from extracted product names."""
    # Remove leading emoji / special chars
    cleaned = re.sub(r"^[\W_]+", "", raw)
    # Remove trailing hashtags
    cleaned = re.sub(r"#\S+", "", cleaned).strip()
    # Collapse whitespace
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned if cleaned else raw
