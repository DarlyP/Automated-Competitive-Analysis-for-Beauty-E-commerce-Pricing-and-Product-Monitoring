import polars as pl
import uuid

def audit_and_deduplicate_identities(df: pl.DataFrame, run_id: str, config) -> tuple[pl.DataFrame, pl.DataFrame, pl.DataFrame]:
    """
    Applies product validity logic, flags non-product fragments,
    and handles same-platform duplicate identities without dropping rows.
    Returns:
    (clean_master_df, non_product_fragments_df, duplicate_identity_review_df)
    """
    if "audit_state" not in df.columns:
        df = df.with_columns(pl.lit(None).cast(pl.Utf8).alias("audit_state"))
        
    df = df.with_columns(
        pl.when(pl.col("audit_state").is_null())
          .then(pl.lit("VALID_PRODUCT"))
          .otherwise(pl.col("audit_state"))
          .alias("audit_state")
    )
    
    if "review_reason" not in df.columns:
        df = df.with_columns(pl.lit(None).cast(pl.Utf8).alias("review_reason"))
    if "canonicalization_method" not in df.columns:
        df = df.with_columns(pl.lit(None).cast(pl.Utf8).alias("canonicalization_method"))
    if "canonicalization_evidence" not in df.columns:
        df = df.with_columns(pl.lit(None).cast(pl.Utf8).alias("canonicalization_evidence"))

    # 1. Flag Non-Product Fragments
    # Case A: Gift cards
    df = df.with_columns(
        pl.when(pl.col("product_name_raw").str.to_lowercase().str.contains("e-gift card|gift card|syarat dan ketentuan"))
        .then(pl.lit("GIFT_CARD_TEMPLATE"))
        .otherwise(pl.col("review_reason"))
        .alias("review_reason"),
        
        pl.when(pl.col("product_name_raw").str.to_lowercase().str.contains("e-gift card|gift card|syarat dan ketentuan"))
        .then(pl.lit("HEURISTIC"))
        .otherwise(pl.col("canonicalization_method"))
        .alias("canonicalization_method"),
        
        pl.when(pl.col("product_name_raw").str.to_lowercase().str.contains("e-gift card|gift card|syarat dan ketentuan"))
        .then(pl.lit("Title explicitly contains gift card or T&C keywords"))
        .otherwise(pl.col("canonicalization_evidence"))
        .alias("canonicalization_evidence"),
        
        pl.when(pl.col("product_name_raw").str.to_lowercase().str.contains("e-gift card|gift card|syarat dan ketentuan"))
        .then(pl.lit("DETERMINISTIC_NON_PRODUCT"))
        .otherwise(pl.col("audit_state"))
        .alias("audit_state")
    )
    
    # Case B: Generic Attributes
    generic_names = ["refill", "bundle", "sabun mandi cair", "sikat gigi", "lightening"]
    df = df.with_columns(
        pl.when((pl.col("audit_state") == "VALID_PRODUCT") & pl.col("product_name_clean").str.to_lowercase().is_in(generic_names))
        .then(pl.lit("NAVIGATION_OR_TEMPLATE_RECORD"))
        .otherwise(pl.col("review_reason"))
        .alias("review_reason"),
        
        pl.when((pl.col("audit_state") == "VALID_PRODUCT") & pl.col("product_name_clean").str.to_lowercase().is_in(generic_names))
        .then(pl.lit("HEURISTIC"))
        .otherwise(pl.col("canonicalization_method"))
        .alias("canonicalization_method"),
        
        pl.when((pl.col("audit_state") == "VALID_PRODUCT") & pl.col("product_name_clean").str.to_lowercase().is_in(generic_names))
        .then(pl.lit("Product name is a generic template lacking specific brand or variant"))
        .otherwise(pl.col("canonicalization_evidence"))
        .alias("canonicalization_evidence"),
        
        pl.when((pl.col("audit_state") == "VALID_PRODUCT") & pl.col("product_name_clean").str.to_lowercase().is_in(generic_names))
        .then(pl.lit("DETERMINISTIC_NON_PRODUCT"))
        .otherwise(pl.col("audit_state"))
        .alias("audit_state")
    )
    
    # 2. Same-platform duplicate identity audit
    group_cols = [
        "platform", "brand_clean", "product_name_clean", 
        "size_value", "size_unit", "pack_count", "variant_name_clean",
        "normal_price_raw"
    ]
    if "wtcid_code" in df.columns:
        group_cols.append("wtcid_code")
    
    df = df.with_columns([
        (pl.col("audit_state") == "CANONICAL_PRODUCT").cast(pl.Int32).alias("_is_canonical")
    ])
    df = df.sort(["_is_canonical", "scraped_at_utc"], descending=[True, True])
    df = df.drop("_is_canonical")
    df = df.with_columns(
        pl.int_range(0, pl.len()).over(group_cols).alias("dup_rank")
    )
    
    # Assign parent fields for duplicates based on rank 0
    parent_cols = group_cols + [
        pl.col("record_id").alias("parent_record_id"),
        pl.col("source_observation_id").alias("parent_source_observation_id")
    ]
    
    parent_map = df.filter(pl.col("dup_rank") == 0).select(parent_cols)
    
    df = df.join(parent_map, on=group_cols, how="left")
    
    df = df.with_columns(
        pl.when((pl.col("dup_rank") > 0) & pl.col("audit_state").is_in(["VALID_PRODUCT", "CANONICAL_PRODUCT"]))
          .then(pl.lit("EXACT_DUPLICATE"))
          .when(pl.col("audit_state") == "VALID_PRODUCT")
          .then(pl.lit("CANONICAL_PRODUCT"))
          .otherwise(pl.col("audit_state"))
          .alias("audit_state")
    )
    
    # Export alias bridge for CANONICAL_PRODUCT duplicates (e.g. Case A WTCID duplicates)
    alias_bridge = df.filter((pl.col("dup_rank") > 0) & (pl.col("platform") == "WATSONS") & pl.col("wtcid_code").is_not_null() if "wtcid_code" in df.columns else pl.lit(False))
    if alias_bridge.height > 0:
        parent_keys = parent_map.select([
            pl.col("parent_record_id"), 
            pl.col("wtcid_code").alias("parent_wtcid_code")
        ]).unique("parent_record_id")
        
        alias_bridge = alias_bridge.join(parent_keys, left_on="parent_record_id", right_on="parent_record_id", how="left")
        bridge_export = alias_bridge.select([
            pl.col("wtcid_code").alias("alias_wtcid"),
            pl.col("parent_wtcid_code").alias("primary_wtcid"),
            pl.col("record_id").alias("alias_record_id"),
            pl.col("parent_record_id"),
            pl.lit("MERGED_AS_EXACT_DUPLICATE").alias("alias_reason")
        ])
        
        # We need to save this to output directory. Since out_dir logic is in pipeline, we can just save it to a known location, or return it.
        # Let's return it as a 4th element.

    non_products_df = df.filter(pl.col("audit_state") == "DETERMINISTIC_NON_PRODUCT")
    duplicate_review_df = df.filter(pl.col("audit_state") == "EXACT_DUPLICATE")
    
    return df, non_products_df, duplicate_review_df, bridge_export if alias_bridge.height > 0 else None
