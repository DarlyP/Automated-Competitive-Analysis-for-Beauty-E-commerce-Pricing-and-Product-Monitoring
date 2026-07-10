import polars as pl

def standardize_prices(
    df: pl.LazyFrame,
    normal_col: str,
    sale_col: str,
    discount_col: str = None
) -> pl.LazyFrame:
    """Standardizes pricing and promo info. Handles nulls, negatives, and anomaly flags."""
    
    # PRESERVE ORIGINAL SOURCE PRICES EXPLICITLY
    df = df.with_columns([
        pl.col(normal_col).alias("normal_price_source"),
        pl.col(sale_col).alias("sale_price_source")
    ])
    
    # 1. Base clean numeric conversion. Map values <= 0 to Null
    df = df.with_columns([
        pl.when(pl.col("normal_price_source") <= 0).then(None).otherwise(pl.col("normal_price_source")).alias("normal_price_raw"),
        pl.when(pl.col("sale_price_source") <= 0).then(None).otherwise(pl.col("sale_price_source")).alias("sale_price_raw"),
    ])
    
    # Check if beautyhaul range cols exist (min_price, max_price inside their cleaner)
    # The pipeline requires min/max columns. Since most sources don't have variants mapped to ranges here:
    if "min_price" in df.collect_schema().names():
        df = df.with_columns([
            pl.col("min_price").alias("sale_price_min"),
            pl.col("max_price").alias("sale_price_max"),
            pl.col("min_price").alias("normal_price_min"),
            pl.col("max_price").alias("normal_price_max"),
        ])
    else:
        df = df.with_columns([
            pl.col("sale_price_raw").alias("sale_price_min"),
            pl.col("sale_price_raw").alias("sale_price_max"),
            pl.col("normal_price_raw").alias("normal_price_min"),
            pl.col("normal_price_raw").alias("normal_price_max"),
        ])
    
    # 3. effective_price_min = sale_price_min if valid promo else normal_price_min
    df = df.with_columns([
        pl.when(pl.col("sale_price_min").is_not_null() & (pl.col("sale_price_min") < pl.col("normal_price_min")))
          .then(pl.col("sale_price_min"))
          .otherwise(pl.col("normal_price_min"))
          .alias("effective_price_min"),
          
        pl.when(pl.col("sale_price_max").is_not_null() & (pl.col("sale_price_max") < pl.col("normal_price_max")))
          .then(pl.col("sale_price_max"))
          .otherwise(pl.col("normal_price_max"))
          .alias("effective_price_max"),
          
        pl.when(pl.col("sale_price_min").is_not_null() & (pl.col("sale_price_min") < pl.col("normal_price_min")))
          .then(True)
          .otherwise(False)
          .alias("is_promo_computed")
    ])
    
    # 6. Recompute discount
    df = df.with_columns([
        pl.when(pl.col("is_promo_computed"))
          .then(pl.col("normal_price_raw") - pl.col("sale_price_raw"))
          .otherwise(0)
          .alias("discount_amount"),
          
        pl.when(pl.col("is_promo_computed"))
          .then(((pl.col("normal_price_raw") - pl.col("sale_price_raw")) / pl.col("normal_price_raw")) * 100)
          .otherwise(0)
          .alias("discount_percent_computed")
    ])
    
    # 7 & 8 & 9 Flags
    if discount_col:
        df = df.with_columns(pl.col(discount_col).alias("discount_percent_source"))
    else:
        df = df.with_columns(pl.lit(None).cast(pl.Float64).alias("discount_percent_source"))
        
    # Anomaly checks
    extreme_values = [1, 10, 100, 1000]
    df = df.with_columns([
        pl.when(pl.col("effective_price_min").is_null())
          .then(pl.lit("MISSING_PRICE"))
          .when(pl.col("normal_price_raw").is_in(extreme_values))
          .then(pl.lit("PLACEHOLDER_PRICE"))
          .when(pl.col("sale_price_raw").is_in(extreme_values))
          .then(pl.lit("PLACEHOLDER_PRICE"))
          .when((pl.col("effective_price_min") < 1000) | (pl.col("effective_price_max") > 50000000))
          .then(pl.lit("EXTREME_PRICE_QUARANTINE"))
          .when(pl.col("discount_percent_computed") > 90)
          .then(pl.lit("HIGH_DISCOUNT_QUARANTINE"))
          .when(pl.col("discount_percent_computed") < 0)
          .then(pl.lit("NEGATIVE_DISCOUNT_QUARANTINE"))
          .when(pl.col("sale_price_raw") > pl.col("normal_price_raw"))
          .then(pl.lit("SALE_GREATER_THAN_NORMAL"))
          .otherwise(pl.lit("VALID"))
          .alias("price_quality_flag_final")
    ])
    
    # Incorporate upstream quality flags if they exist (e.g. from Sociolla `price_usable`)
    if "price_usable" in df.collect_schema().names():
        df = df.with_columns([
            pl.when((pl.col("price_usable") == False) | (pl.col("price_usable") == "false"))
              .then(pl.lit("UPSTREAM_INVALID_PRICE"))
              .otherwise(pl.col("price_quality_flag_final"))
              .alias("price_quality_flag_final")
        ])
        
    if "source_price_usable" in df.collect_schema().names():
        df = df.with_columns([
            pl.when((pl.col("source_price_usable") == False) | (pl.col("source_price_usable") == "false"))
              .then(pl.lit("UPSTREAM_INVALID_PRICE"))
              .otherwise(pl.col("price_quality_flag_final"))
              .alias("price_quality_flag_final")
        ])
    
    # Price analysis eligible flag
    df = df.with_columns([
        (pl.col("effective_price_min").is_not_null() & 
         (pl.col("price_quality_flag_final") == "VALID"))
        .alias("price_analysis_eligible")
    ])
    
    df = df.with_columns([
        (pl.col("price_analysis_eligible") & pl.col("is_promo_computed"))
        .alias("promo_analysis_eligible")
    ])
    
    # Explicitly set PRICE_REDUCTION_UNSPECIFIED if promo_type is null but a discount exists
    if "promo_type" not in df.collect_schema().names():
        df = df.with_columns(pl.lit(None).cast(pl.Utf8).alias("promo_type"))
        
    df = df.with_columns([
        pl.when(
            (pl.col("normal_price_raw") > pl.col("sale_price_raw")) & 
            (pl.col("normal_price_raw") > 0) & 
            (pl.col("sale_price_raw") > 0) & 
            (pl.col("promo_type").is_null() | (pl.col("promo_type") == ""))
        )
        .then(pl.lit("PRICE_REDUCTION_UNSPECIFIED"))
        .otherwise(pl.col("promo_type"))
        .alias("promo_type")
    ])
    
    return df
