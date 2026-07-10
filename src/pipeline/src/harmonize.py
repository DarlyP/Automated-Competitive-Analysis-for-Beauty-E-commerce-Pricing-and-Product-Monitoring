import polars as pl
from datetime import datetime

def set_temporal_tier(df: pl.DataFrame) -> pl.DataFrame:
    # Requires scraped_at_utc. We convert to snapshot_date
    df = df.with_columns([
        pl.col("scraped_at_utc").str.slice(0, 10).alias("snapshot_date") # assume YYYY-MM-DD
    ])
    
    # Calculate group min and max
    metrics = df.group_by("cross_market_product_id").agg([
        pl.col("snapshot_date").min().alias("group_min_snapshot_date"),
        pl.col("snapshot_date").max().alias("group_max_snapshot_date")
    ])
    
    df = df.join(metrics, on="cross_market_product_id", how="left")
    
    # Parse dates and calc gap
    df = df.with_columns([
        pl.col("group_min_snapshot_date").str.to_date("%Y-%m-%d").alias("dt_min"),
        pl.col("group_max_snapshot_date").str.to_date("%Y-%m-%d").alias("dt_max")
    ])
    
    df = df.with_columns([
        (pl.col("dt_max") - pl.col("dt_min")).dt.total_days().alias("snapshot_gap_days")
    ])
    
    df = df.with_columns([
        pl.when(pl.col("snapshot_gap_days") <= 3).then(pl.lit("STRICT"))
          .when(pl.col("snapshot_gap_days") <= 7).then(pl.lit("ACCEPTABLE"))
          .when(pl.col("snapshot_gap_days") <= 14).then(pl.lit("WEAK"))
          .otherwise(pl.lit("NOT_COMPARABLE"))
          .alias("temporal_comparison_tier")
    ])
    
    return df

def ensure_optional_columns(
    df: pl.DataFrame | pl.LazyFrame,
) -> pl.DataFrame | pl.LazyFrame:
    schema = df.collect_schema().names() if hasattr(df, "collect_schema") else df.columns
    
    defaults = {
        "category_l2": pl.lit(None).cast(pl.Utf8),
        "category_l3": pl.lit(None).cast(pl.Utf8),
        "promo_type": pl.lit(None).cast(pl.Utf8),
        "country_code": pl.lit("ID").cast(pl.Utf8),
        "country": pl.lit("Indonesia").cast(pl.Utf8),
        "channel": pl.col("platform"),
        "price_quality_flag_final": pl.lit("UNKNOWN").cast(pl.Utf8),
        "identity_quality_flag": pl.lit("UNKNOWN").cast(pl.Utf8),
    }
    
    cols_to_add = []
    for col, default_expr in defaults.items():
        if col not in schema:
            cols_to_add.append(default_expr.alias(col))
            
    if cols_to_add:
        df = df.with_columns(cols_to_add)
        
    return df

def set_eligibility_flags(df: pl.DataFrame) -> pl.DataFrame:
    df = ensure_optional_columns(df)
    
    df = df.with_columns([
        (pl.col("price_analysis_eligible") & 
         pl.coalesce(pl.col("sale_price_min"), pl.col("normal_price_min")).is_not_null() & 
         (pl.coalesce(pl.col("sale_price_min"), pl.col("normal_price_min")) > 0) & 
         (pl.col("price_quality_flag_final") == "VALID")).alias("price_analysis_ready"),
         
        (pl.col("promo_analysis_eligible") & 
         (pl.col("normal_price_raw") > pl.col("sale_price_raw")) & 
         (pl.col("discount_percent_computed") > 0) & 
         (pl.col("discount_percent_computed") <= 90)).alias("discount_analysis_ready"),
         
        (pl.col("category_l1") != "UNKNOWN").alias("category_l1_analysis_ready"),
        ((pl.col("category_l1") != "UNKNOWN") & (pl.col("category_l2").is_not_null())).alias("category_hierarchical_analysis_ready"),
        (pl.col("brand_clean").is_not_null() & pl.col("product_core_name").is_not_null() & (pl.col("identity_quality_flag") == "VALID")).alias("identity_analysis_ready")
    ])
    
    df = df.with_columns([
        (pl.col("discount_analysis_ready") & 
         pl.col("promo_type").is_not_null() & 
         (pl.col("promo_type") != "PRICE_REDUCTION_UNSPECIFIED") & 
         (pl.col("promo_type") != "UNKNOWN")).alias("promo_mechanism_analysis_ready"),
         
        # Backward compatibility for existing code that checks promo_analysis_ready and category_analysis_ready
        pl.col("discount_analysis_ready").alias("promo_analysis_ready"),
        pl.col("category_l1_analysis_ready").alias("category_analysis_ready")
    ])

    # First define record-level eligibility
    df = df.with_columns([
        (pl.col("price_analysis_ready") &
         (pl.col("match_status").is_in(["EXACT", "HIGH_CONFIDENCE"])) &
         (pl.col("temporal_comparison_tier") != "NOT_COMPARABLE") &
         (pl.col("availability_raw") != "OUT_OF_STOCK")
        ).alias("record_eligible_for_market")
    ])
    
    # Calculate eligible_retailer_count per product
    eligible_counts = df.filter(pl.col("record_eligible_for_market") == True).group_by("cross_market_product_id").agg(
        pl.col("platform").n_unique().alias("eligible_retailer_count")
    )
    
    df = df.join(eligible_counts, on="cross_market_product_id", how="left")
    df = df.with_columns(pl.col("eligible_retailer_count").fill_null(0))
    
    # market_comparison_eligible requires the row itself to be eligible AND the group to have >= 2 eligible platforms
    df = df.with_columns([
        (pl.col("record_eligible_for_market") & (pl.col("eligible_retailer_count") >= 2)).alias("market_comparison_ready"),
        (pl.col("record_eligible_for_market") & (pl.col("eligible_retailer_count") >= 2)).alias("market_comparison_eligible")
    ])
    
    # Create exclusion reason based on the specific failing conditions of this row
    _null_utf8 = pl.lit(None).cast(pl.Utf8)
    df = df.with_columns([
        pl.concat_list([
            pl.when(~pl.col("price_analysis_ready")).then(pl.lit("PRICE_INVALID")).otherwise(_null_utf8),
            pl.when(pl.col("eligible_retailer_count") < 2).then(pl.lit("SINGLE_PLATFORM")).otherwise(_null_utf8),
            pl.when(~pl.col("match_status").is_in(["EXACT", "HIGH_CONFIDENCE"])).then(pl.lit("LOW_MATCH_CONFIDENCE")).otherwise(_null_utf8),
            pl.when(pl.col("temporal_comparison_tier") == "NOT_COMPARABLE").then(pl.lit("TEMPORAL_MISMATCH")).otherwise(_null_utf8),
            pl.when(pl.col("availability_raw") == "OUT_OF_STOCK").then(pl.lit("OUT_OF_STOCK")).otherwise(_null_utf8)
        ]).list.drop_nulls().list.join("|").alias("exclusion_reason")
    ])
    
    temporary_columns = {
        "dt_min",
        "dt_max",
        "record_eligible_for_market",
    }

    existing_columns = set(df.columns)

    columns_to_drop = [
        column
        for column in temporary_columns
        if column in existing_columns
    ]

    if columns_to_drop:
        df = df.drop(columns_to_drop)

    return df
