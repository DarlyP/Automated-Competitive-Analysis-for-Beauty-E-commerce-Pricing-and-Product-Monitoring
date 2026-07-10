import polars as pl
from pathlib import Path
from src.io_utils import scan_csv_safe, logger, write_parquet
from src.config import config
from src.price_validation import standardize_prices

def clean_beautyhaul():
    logger.info("Cleaning Beautyhaul...")
    df = scan_csv_safe(config.beautyhaul_path, add_source_observation_id=True)
    
    # Check if empty
    row_count = df.select(pl.len()).collect().item()
    if row_count == 0:
        logger.warning("Beautyhaul dataset is empty or not found.")
        return pl.LazyFrame(), 0
    
    # Mapping
    df = df.select([
        pl.col("source_observation_id"),
        pl.col("source_row_number"),
        pl.col("raw_record_hash"),
        pl.lit("BEAUTYHAUL").alias("platform"),
        pl.lit("beautyhaul_dataset.csv").alias("source_file"),
        pl.col("product_id").cast(pl.Utf8).alias("source_product_id"),
        pl.col("product_name").cast(pl.Utf8).alias("product_name_raw"),
        pl.col("brand").cast(pl.Utf8).alias("brand_raw"),
        pl.col("product_url").cast(pl.Utf8),
        pl.col("image_url").cast(pl.Utf8),
        pl.col("normal_price").cast(pl.Float64).alias("normal_price_source"),
        pl.col("sale_price").cast(pl.Float64).alias("sale_price_source"),
        pl.col("min_price").cast(pl.Float64).alias("current_price_min_source"),
        pl.col("max_price").cast(pl.Float64).alias("current_price_max_source"),
        pl.col("discount_percent").cast(pl.Float64).alias("discount_percent_source"),
        pl.col("availability").cast(pl.Utf8).alias("availability_raw"),
        pl.col("avg_rating").cast(pl.Float64).alias("rating"),
        pl.col("review_count").cast(pl.Float64).alias("review_count"),
        pl.col("scraped_at").cast(pl.Utf8).alias("scraped_at_utc"),
        
        # Derive promo from is_flash_sale or clearance in name
        pl.col("is_flash_sale").cast(pl.Utf8).alias("is_flash_sale"),
    ])
    
    # Derive category from source URL
    df = df.with_columns([
        pl.when(pl.col("product_url").str.contains(r"/product/skincare/"))
          .then(pl.lit("skincare"))
          .when(pl.col("product_url").str.contains(r"/product/body-care/"))
          .then(pl.lit("body_care"))
          .otherwise(None).alias("category_raw")
    ])
    
    # Price basis variant range
    df = df.with_columns([
        pl.when(pl.col("current_price_min_source") != pl.col("current_price_max_source"))
          .then(pl.lit("VARIANT_RANGE"))
          .otherwise(pl.lit("SINGLE_PRICE"))
          .alias("price_basis")
    ])
    
    # Use standardize prices
    df = standardize_prices(df, "normal_price_source", "sale_price_source", "discount_percent_source")
    
    # Update promo info
    df = df.with_columns([
        pl.when(pl.col("is_flash_sale").str.to_lowercase() == "true")
          .then(True)
          .when(pl.col("product_name_raw").str.to_lowercase().str.contains("clearance sale"))
          .then(True)
          .otherwise(pl.col("is_promo_computed"))
          .alias("is_promo"),
        pl.lit("IDR").alias("currency"),
        pl.lit(None).cast(pl.Utf8).alias("sku")
    ])
    
    return df, row_count
