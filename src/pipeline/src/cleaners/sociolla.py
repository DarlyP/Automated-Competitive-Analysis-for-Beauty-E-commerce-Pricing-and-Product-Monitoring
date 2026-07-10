import polars as pl
from src.io_utils import scan_csv_safe, logger
from src.config import config
from src.price_validation import standardize_prices

def clean_sociolla():
    logger.info("Cleaning Sociolla...")
    df = scan_csv_safe(config.sociolla_path, add_source_observation_id=True)
    
    row_count = df.select(pl.len()).collect().item()
    if row_count == 0:
        return pl.LazyFrame(), 0
        
    df = df.select([
        pl.col("source_observation_id"),
        pl.col("source_row_number"),
        pl.col("raw_record_hash"),
        pl.lit("SOCIOLLA").alias("platform"),
        pl.lit("sociolla_dataset.csv").alias("source_file"),
        pl.col("product_id").cast(pl.Utf8).alias("source_product_id"),
        pl.col("product_name").cast(pl.Utf8).alias("product_name_raw"),
        pl.col("brand_name").cast(pl.Utf8).alias("brand_raw"),
        pl.col("category_name").cast(pl.Utf8).alias("category_raw"),
        pl.col("category_path_raw").cast(pl.Utf8).alias("category_path_raw"),
        pl.col("normal_price").cast(pl.Float64).alias("normal_price_source"),
        pl.col("sale_price").cast(pl.Float64).alias("sale_price_source"),
        pl.col("discount_percent").cast(pl.Float64).alias("discount_percent_source"),
        pl.col("currency_raw").cast(pl.Utf8).alias("currency"),
        pl.col("availability_normalized").cast(pl.Utf8).alias("availability_raw"),
        pl.col("avg_rating").cast(pl.Float64).alias("rating"),
        pl.col("review_count").cast(pl.Float64).alias("review_count"),
        pl.col("canonical_url").cast(pl.Utf8).alias("product_url"),
        pl.col("image_url").cast(pl.Utf8),
        pl.col("scraped_at_utc").cast(pl.Utf8).alias("scraped_at_utc"),
        pl.lit("SINGLE_PRICE").alias("price_basis"),
        pl.lit(None).cast(pl.Utf8).alias("sku"),
        pl.col("price_quality_flag").cast(pl.Utf8),
        pl.col("price_usable").cast(pl.Boolean)
    ])
    
    df = df.with_columns([
        pl.col("normal_price_source").alias("normal_price_source_original"),
        pl.col("sale_price_source").alias("sale_price_source_original"),
        pl.col("discount_percent_source").alias("discount_percent_source_original"),
        pl.col("price_quality_flag").cast(pl.Utf8).alias("source_price_quality_flag"),
        pl.col("price_usable").cast(pl.Boolean).alias("source_price_usable")
    ])

    df = standardize_prices(df, "normal_price_source", "sale_price_source", "discount_percent_source")
    df = df.with_columns(pl.col("is_promo_computed").alias("is_promo"))
    
    # Sociolla specific validation overrides
    # If source price_usable = FALSE or source price_quality_flag contains DISCOUNT_OVER_90 or HIGH_VALUE_REPETITION
    # then price_analysis_ready = false, price_analysis_eligible = false, price_quality_flag_final = SOURCE_PRICE_QUARANTINED
    
    df = df.with_columns([
        pl.when((pl.col("source_price_usable") == False) | 
                (pl.col("source_price_quality_flag").str.contains("DISCOUNT_OVER_90")) |
                (pl.col("source_price_quality_flag").str.contains("HIGH_VALUE_REPETITION")))
          .then(pl.lit("SOURCE_PRICE_QUARANTINED"))
          .otherwise(pl.col("price_quality_flag_final"))
          .alias("price_quality_flag_final"),
          
        pl.when((pl.col("source_price_usable") == False) | 
                (pl.col("source_price_quality_flag").str.contains("DISCOUNT_OVER_90")) |
                (pl.col("source_price_quality_flag").str.contains("HIGH_VALUE_REPETITION")))
          .then(False)
          .otherwise(pl.col("price_analysis_eligible"))
          .alias("price_analysis_eligible")
    ])
    
    # price_analysis_ready is set globally later in pipeline.py.
    return df, row_count
