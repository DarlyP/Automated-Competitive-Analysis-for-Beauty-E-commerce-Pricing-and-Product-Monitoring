import polars as pl

def calculate_market_metrics(df: pl.DataFrame) -> pl.DataFrame:
    # 1. Total (raw) retailer_count
    platform_count = df.group_by("cross_market_product_id").agg(
        pl.col("platform").n_unique().alias("retailer_count")
    )
    df = df.join(platform_count, on="cross_market_product_id", how="left")
    
    # 2. Candidate metrics per group for initially eligible rows
    candidate_metrics = df.filter(pl.col("market_comparison_eligible") == True).group_by("cross_market_product_id").agg([
        pl.col("effective_price_min").min().alias("candidate_market_min_price"),
        pl.col("effective_price_min").max().alias("candidate_market_max_price")
    ])
    df = df.join(candidate_metrics, on="cross_market_product_id", how="left")
    
    df = df.with_columns([
        (pl.col("candidate_market_max_price") / pl.col("candidate_market_min_price")).alias("candidate_price_ratio")
    ])
    
    # 3. Apply comparison exclusions
    df_cols = df.collect_schema().names() if hasattr(df, "collect_schema") else df.columns
    exclusion_col = pl.col("exclusion_reason") if "exclusion_reason" in df_cols else pl.lit(None).cast(pl.Utf8)
    
    df = df.with_columns([
        pl.when((pl.col("market_comparison_eligible") == True) & (pl.col("candidate_price_ratio") > 3.0))
          .then(pl.lit("REVIEW_REQUIRED"))
          .otherwise(pl.lit("VALID"))
          .alias("comparison_status"),
          
        pl.when((pl.col("market_comparison_eligible") == True) & (pl.col("candidate_price_ratio") > 3.0))
          .then(pl.lit("EXTREME_PRICE_GAP"))
          .otherwise(pl.lit(None).cast(pl.Utf8))
          .alias("comparison_review_reason"),
          
        pl.when((pl.col("market_comparison_eligible") == True) & (pl.col("candidate_price_ratio") > 3.0))
          .then(pl.lit("EXTREME_PRICE_GAP"))
          .otherwise(exclusion_col)
          .alias("exclusion_reason"),
          
        pl.when(pl.col("candidate_price_ratio") > 3.0)
          .then(False)
          .otherwise(pl.col("market_comparison_eligible"))
          .alias("market_comparison_eligible")
    ])
    
    # 4. Calculate eligible_retailer_count AFTER exclusions
    elig_count = df.filter(pl.col("market_comparison_eligible") == True).group_by("cross_market_product_id").agg(
        pl.col("platform").n_unique().alias("eligible_retailer_count")
    )
    df = df.join(elig_count, on="cross_market_product_id", how="left").with_columns(
        pl.col("eligible_retailer_count").fill_null(0)
    )
    
    # Final invariant check: if eligible_retailer_count < 2, it's not eligible
    df = df.with_columns([
        pl.when(pl.col("eligible_retailer_count") < 2)
          .then(False)
          .otherwise(pl.col("market_comparison_eligible"))
          .alias("market_comparison_eligible")
    ])
    
    # 5. Calculate final market metrics only for eligible rows
    final_metrics = df.filter(pl.col("market_comparison_eligible") == True).group_by("cross_market_product_id").agg([
        pl.col("effective_price_min").min().alias("market_min_price"),
        pl.col("effective_price_min").max().alias("market_max_price"),
        pl.col("effective_price_min").median().alias("market_median_price")
    ])
    df = df.join(final_metrics, on="cross_market_product_id", how="left")
    
    # 6. Add derived metrics and ensure they are null when ineligible
    df = df.with_columns([
        pl.when(pl.col("market_comparison_eligible") == True)
          .then(pl.col("effective_price_min") - pl.col("market_min_price"))
          .otherwise(None)
          .alias("price_gap_to_market_min"),
          
        pl.when(pl.col("market_comparison_eligible") == True)
          .then(pl.col("effective_price_min") / pl.col("market_median_price"))
          .otherwise(None)
          .alias("price_index_vs_market_median"),
          
        pl.when((pl.col("market_comparison_eligible") == True) & (pl.col("effective_price_min") == pl.col("market_min_price")))
          .then(True)
          .when(pl.col("market_comparison_eligible") == True)
          .then(False)
          .otherwise(None)
          .alias("is_market_cheapest")
    ])
    
    # 7. Rank only over eligible rows
    df = df.with_columns([
        pl.when(pl.col("market_comparison_eligible") == True)
          .then(pl.col("effective_price_min").rank("min").over("cross_market_product_id"))
          .otherwise(None)
          .alias("price_rank"),
          
        pl.when(pl.col("market_comparison_eligible") == True)
          .then(pl.col("discount_percent_computed").rank("min", descending=True).over("cross_market_product_id"))
          .otherwise(None)
          .alias("discount_rank")
    ])
    
    # Write review report
    from src.config import config
    review_df = df.filter(pl.col("comparison_status") == "REVIEW_REQUIRED")
    
    try:
        materialized = review_df.collect() if hasattr(review_df, "collect") else review_df
        schema_dict = {
            "pipeline_run_id": pl.Utf8, "cross_market_product_id": pl.Utf8, "product_name": pl.Utf8,
            "platform_prices": pl.Utf8, "candidate_market_min_price": pl.Float64,
            "candidate_market_max_price": pl.Float64, "candidate_price_ratio": pl.Float64,
            "match_status": pl.Utf8, "comparison_status": pl.Utf8,
            "review_reason": pl.Utf8, "review_status": pl.Utf8, "review_notes": pl.Utf8
        }
        if materialized.height > 0:
            if "pipeline_run_id" not in materialized.columns:
                materialized = materialized.with_columns(pl.lit("").alias("pipeline_run_id"))
                
            group_level = materialized.group_by("cross_market_product_id").agg([
                pl.first("pipeline_run_id"),
                pl.first("product_core_name").alias("product_name"),
                pl.format("{}: {}", pl.col("platform"), pl.col("effective_price_min")).alias("platform_prices"),
                pl.first("candidate_market_min_price"),
                pl.first("candidate_market_max_price"),
                pl.first("candidate_price_ratio"),
                pl.first("match_status"),
                pl.first("comparison_status"),
                pl.first("comparison_review_reason").alias("review_reason"),
            ]).with_columns([
                pl.col("platform_prices").list.join(" | "),
                pl.lit("PENDING").alias("review_status"),
                pl.lit("").alias("review_notes")
            ])
            cols = [c for c in schema_dict.keys() if c in group_level.columns]
            # Ensure out_dir is properly handled for pipeline_run_id
            run_id_val = group_level["pipeline_run_id"][0]
            out_p = (config.runs_dir / run_id_val) if run_id_val and run_id_val != "default_run" else config.output_dir
            out_p.mkdir(parents=True, exist_ok=True)
            group_level.select(cols).write_csv(out_p / "market_comparison_review.csv")
        else:
            pl.DataFrame(schema=schema_dict).write_csv(config.output_dir / "market_comparison_review.csv")
    except Exception as e:
        pl.DataFrame(schema=schema_dict).write_csv(config.output_dir / "market_comparison_review.csv")
        
    return df
