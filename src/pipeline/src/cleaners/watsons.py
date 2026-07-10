import polars as pl
import json
import re
import hashlib
from src.io_utils import scan_csv_safe, logger
from src.config import config
from src.price_validation import standardize_prices
from src.cleaners.watsons_canonicalizer import canonicalize_watsons

def extract_prices_from_promo_text(text: str):
    """
    Extracts sale price and normal price from a promo text string.
    Returns a tuple of (sale_price, normal_price).
    """
    if not text or not isinstance(text, str):
        return None, None
        
    matches = re.findall(r'Rp\s*([\d\.]+)', text)
    if not matches:
        return None, None
        
    prices = []
    for m in matches:
        try:
            val = float(m.replace('.', ''))
            prices.append(val)
        except ValueError:
            pass
            
    if not prices:
        return None, None
        
    if len(prices) == 1:
        return prices[0], None
        
    prices = sorted(prices)
    return prices[0], prices[-1]

def parse_watsons_promo(promo_json_str: str) -> dict:
    res = {
        "sale_price_extracted": None,
        "normal_price_extracted": None,
        "promo_type": None,
        "promo_label": None,
        "promo_text": None,
        "bundle_status": "UNKNOWN",
        "discount_percent_source": None,
        "discount_amount_source": None,
        "price_reason": "NO_PROMO_JSON"
    }
    
    if not promo_json_str or not isinstance(promo_json_str, str):
        return res
        
    try:
        promos = json.loads(promo_json_str)
        if not isinstance(promos, list) or len(promos) == 0:
            res["price_reason"] = "PROMO_JSON_EMPTY"
            return res
            
        all_types = []
        all_labels = []
        all_texts = []
        
        for promo in promos:
            p_type = promo.get('promo_type', promo.get('type', ''))
            p_label = promo.get('promo_label', promo.get('label', ''))
            p_text = promo.get('promo_text', promo.get('name', ''))
            
            if p_type: all_types.append(p_type)
            if p_label: all_labels.append(p_label)
            if p_text: all_texts.append(p_text)
            
        res["promo_type"] = " | ".join(sorted(set(all_types))) if all_types else None
        res["promo_label"] = " | ".join(sorted(set(all_labels))) if all_labels else None
        res["promo_text"] = " | ".join(all_texts) if all_texts else None
        
        full_text_lower = (res["promo_text"] or "").lower()
        if "buy 1 get 1" in full_text_lower or "bundle" in full_text_lower or "b1g1" in full_text_lower or "gratis" in full_text_lower:
            res["bundle_status"] = "BUNDLE"
            
        # Try to find discount percent in the text (e.g., "Diskon 50%")
        pct_match = re.search(r'(\d+(?:\.\d+)?)\s*%', full_text_lower)
        if pct_match:
            res["discount_percent_source"] = float(pct_match.group(1))
            
        if not all_texts:
            res["price_reason"] = "NO_PROMO_TEXT"
            return res
            
        # We still parse prices from the first meaningful text or full text
        sale, normal = extract_prices_from_promo_text(" ".join(all_texts))
        
        if sale is None:
            res["price_reason"] = "NO_PRICE_IN_PROMO"
            return res
            
        res["sale_price_extracted"] = sale
        if normal is None:
            res["price_reason"] = "SINGLE_UNLABELLED_PRICE"
        else:
            res["normal_price_extracted"] = normal
            res["discount_amount_source"] = normal - sale
            
            matches = re.findall(r'Rp\s*([\d\.]+)', " ".join(all_texts))
            if len(matches) > 2:
                res["price_reason"] = "MULTIPLE_PRICE_AMBIGUOUS"
            else:
                res["price_reason"] = "VALID_PROMO_PRICES"
            
    except Exception:
        res["price_reason"] = "PROMO_JSON_PARSE_FAILED"
        
    return res

def clean_watsons():
    logger.info("Cleaning Watsons...")
    df = scan_csv_safe(config.watsons_path, add_source_observation_id=True)
    
    # Get original row count before filtering/dedup
    raw_count_df = df.select(pl.len()).collect()
    raw_input_rows = raw_count_df.item() if raw_count_df.height > 0 else 0
    
    columns_to_keep = [
        "source_observation_id", "source_row_number", "raw_record_hash",
        "image_alt_raw", "image_url_raw_raw", "promo_count_raw", 
        "promo_types_raw", "promo_labels_raw", "promo_raw_json", 
        "variant_count_raw", "variants_raw_json", "source_url", 
        "response_url", "captured_at", "quality_flag", "raw_record_id"
    ]
    
    available_cols = df.collect_schema().names()
    to_select = [c for c in columns_to_keep if c in available_cols]
    if not to_select:
        return pl.LazyFrame(), raw_input_rows
        
    df = df.select(to_select)
    
    df = df.with_columns([
        pl.lit("WATSONS").alias("platform"),
        pl.lit("watson_dataset.csv").alias("source_file"),
        pl.col("image_alt_raw").cast(pl.Utf8).alias("product_name_raw"),
        pl.col("image_url_raw_raw").cast(pl.Utf8).alias("image_url"),
        pl.col("captured_at").cast(pl.Utf8).alias("scraped_at_utc"),
        pl.col("source_url").cast(pl.Utf8).alias("product_url"),
        pl.lit(None).cast(pl.Utf8).alias("sku"),
        pl.lit(None).cast(pl.Utf8).alias("category_raw"),
        pl.lit(None).cast(pl.Float64).alias("rating"),
        pl.lit(None).cast(pl.Float64).alias("review_count"),
        pl.lit("UNKNOWN").alias("availability_raw"),
        pl.lit("IDR").alias("currency")
    ])
    
    df = df.with_columns([
        pl.col("product_url").alias("source_listing_url"),
        pl.lit(None).cast(pl.Utf8).alias("canonical_product_url"),
        pl.col("response_url").cast(pl.Utf8).alias("product_card_source")
    ])

    df = df.with_columns([
        pl.when(pl.col("product_name_raw").str.contains(r"^[A-Z0-9\s]+ - "))
          .then(pl.col("product_name_raw").str.extract(r"^([A-Z0-9\s]+) - ", 1))
          .otherwise(None)
          .alias("brand_raw")
    ])
    
    struct_dtype = pl.Struct([
        pl.Field("sale_price_extracted", pl.Float64),
        pl.Field("normal_price_extracted", pl.Float64),
        pl.Field("promo_type", pl.Utf8),
        pl.Field("promo_label", pl.Utf8),
        pl.Field("promo_text", pl.Utf8),
        pl.Field("bundle_status", pl.Utf8),
        pl.Field("discount_percent_source", pl.Float64),
        pl.Field("discount_amount_source", pl.Float64),
        pl.Field("price_reason", pl.Utf8)
    ])
    
    df = df.with_columns(
        pl.col("promo_raw_json").map_elements(parse_watsons_promo, return_dtype=struct_dtype).alias("parsed_promo")
    ).unnest("parsed_promo")
    
    df, df_report, linked_fragments = canonicalize_watsons(df)
    
    import os
    out_dir = config.runs_dir / "latest"
    os.makedirs(out_dir, exist_ok=True)
    df_report.collect().write_csv(out_dir / "watsons_product_canonicalization.csv")
    
    df = df.with_columns([
        pl.col("raw_record_id").alias("source_product_id")
    ])
    
    df = df.with_columns([
        pl.col("normal_price_extracted").alias("normal_price_source"),
        pl.col("sale_price_extracted").alias("sale_price_source"),
        pl.lit("SINGLE_PRICE").alias("price_basis")
    ])
    
    df = standardize_prices(df, "normal_price_source", "sale_price_source")
    
    df = df.with_columns([
        pl.when(pl.col("sale_price_source").is_null())
          .then(False)
          .otherwise(pl.col("price_analysis_eligible"))
          .alias("price_analysis_eligible")
    ])
    
    df = df.with_columns(pl.col("is_promo_computed").alias("is_promo"))
    
    return df, raw_input_rows, linked_fragments
