import polars as pl
from src.io_utils import scan_csv_safe, logger
from src.config import config
from src.price_validation import standardize_prices

def clean_dandanku():
    logger.info("Cleaning Dandanku...")
    df = scan_csv_safe(config.dandanku_path, add_source_observation_id=True)
    
    row_count = df.select(pl.len()).collect().item()
    if row_count == 0:
        return pl.LazyFrame(), 0
        
    df = df.select([
        pl.col("source_observation_id"),
        pl.col("source_row_number"),
        pl.col("raw_record_hash"),
        pl.lit("DANDAN").alias("platform"),
        pl.lit("dandanku_dataset.csv").alias("source_file"),
        pl.col("product_id").cast(pl.Utf8).alias("source_product_id"),
        pl.col("sku").cast(pl.Utf8).alias("sku"),
        pl.col("product_name").cast(pl.Utf8).alias("product_name_raw"),
        pl.col("brand").cast(pl.Utf8).alias("brand_raw"),
        pl.col("category_path").cast(pl.Utf8).alias("category_raw"),
        pl.col("normal_price").cast(pl.Float64).alias("normal_price_source"),
        pl.col("sale_price").cast(pl.Float64).alias("sale_price_source"),
        pl.col("currency").cast(pl.Utf8).alias("currency"),
        
        # Availability missing defaults to UNKNOWN
        pl.when(pl.col("availability").is_null() | (pl.col("availability") == ""))
          .then(pl.lit("UNKNOWN"))
          .otherwise(pl.col("availability").cast(pl.Utf8))
          .alias("availability_raw"),
          
        pl.col("rating").cast(pl.Float64).alias("rating"),
        pl.col("review_count").cast(pl.Float64).alias("review_count"),
        pl.col("product_url").cast(pl.Utf8),
        pl.col("image_url").cast(pl.Utf8),
        pl.col("scraped_at").cast(pl.Utf8).alias("scraped_at_utc"),
        pl.lit("SINGLE_PRICE").alias("price_basis")
    ])
    
    df = standardize_prices(df, "normal_price_source", "sale_price_source")
    df = df.with_columns(pl.col("is_promo_computed").alias("is_promo"))
    
    return df, row_count
