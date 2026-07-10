import polars as pl
import os
from src.config import config

def calculate_title_score(title_col):
    lower_title = title_col.str.to_lowercase().fill_null("")
    
    return (
        pl.when(lower_title == "").then(0)
        .when(lower_title.str.contains("front-zoom|front-prodcat|back-zoom")).then(-100)
        .otherwise(
            # Base length score up to 50
            pl.min_horizontal(title_col.str.len_chars(), 50) + 
            # Bonus for having a typical beauty product type
            pl.when(lower_title.str.contains(r"shampoo|mask|foundation|serum|cream|lotion|cleanser|powder|lipstick|cushion|wash|foam|lipstick|lipmatte")).then(50).otherwise(0) +
            # Bonus for having a typical size indicator
            pl.when(lower_title.str.contains(r"\d+\s*(ml|g|kg|oz|l)\b")).then(30).otherwise(0) -
            # Penalty for filename-like WTCID
            pl.when(lower_title.str.contains(r"^wtcid-\d+$")).then(100).otherwise(0) -
            pl.when(lower_title.str.contains(r"^[0-9a-f]{32}$")).then(100).otherwise(0) -
            pl.when(lower_title.str.contains(r"\.(jpg|png|jpeg|webp)$")).then(100).otherwise(0) -
            pl.when(lower_title.str.contains(r"^(image|img|pic|photo)\s*\d*$")).then(100).otherwise(0) -
            pl.when(lower_title.str.contains(r"^(shade|color|colour)\s*[a-z0-9\-]*$")).then(100).otherwise(0) -
            pl.when(lower_title.str.contains("wtcid-") & ~lower_title.str.contains(r"^wtcid-\d+$")).then(30).otherwise(0) -
            pl.when(lower_title.str.contains(r"^[a-z0-9\s\-]+$") & (title_col.str.len_chars() < 20)).then(20).otherwise(0)
        )
    )

def canonicalize_watsons(df):
    # WTCID Extraction
    df = df.with_columns([
        pl.when(pl.col("image_url_raw_raw").str.contains(r"(WTCID-\d+)"))
          .then(pl.col("image_url_raw_raw").str.extract(r"(WTCID-\d+)"))
          .when(pl.col("product_url").str.contains(r"(WTCID-\d+)"))
          .then(pl.col("product_url").str.extract(r"(WTCID-\d+)"))
          .when(pl.col("product_card_source").str.contains(r"(WTCID-\d+)"))
          .then(pl.col("product_card_source").str.extract(r"(WTCID-\d+)"))
          .otherwise(None)
          .alias("wtcid_code")
    ])
    
    # Priority Canonical Product Key
    df = df.with_columns([
        pl.when(pl.col("wtcid_code").is_not_null())
          .then(pl.col("wtcid_code"))
          .when(pl.col("raw_record_id").is_not_null())
          .then(pl.col("raw_record_id"))
          .otherwise(pl.concat_str([pl.col("image_url_raw_raw").fill_null(""), pl.col("image_alt_raw").fill_null("")]))
          .alias("canonical_product_key")
    ])
    
    # Title Score Calculation
    df = df.with_columns([
        calculate_title_score(pl.col("image_alt_raw")).alias("title_quality_score")
    ])
    
    # Calculate Evidence Score
    df = df.with_columns([
        (
            pl.col("image_alt_raw").is_not_null().cast(pl.Int32) * 10 + 
            pl.col("image_url_raw_raw").is_not_null().cast(pl.Int32) * 5 + 
            pl.col("sale_price_extracted").is_not_null().cast(pl.Int32) * 20 + 
            pl.col("promo_raw_json").is_not_null().cast(pl.Int32) * 5 +
            (pl.col("title_quality_score") > 20).cast(pl.Int32) * 10
        ).alias("evidence_score")
    ])
    
    # Sort so that the first row in the group is the best one
    df = df.sort(["canonical_product_key", "title_quality_score", "evidence_score", "scraped_at_utc"], descending=[False, True, True, True])
    
    # Generate canonicalization report elements
    df_report = df.group_by("canonical_product_key").agg([
        pl.col("wtcid_code").drop_nulls().first().alias("wtcid_code"),
        pl.col("raw_record_id").first().alias("selected_record_id"),
        pl.len().alias("source_observation_count"),
        pl.col("product_name_raw").drop_nulls().head(1).alias("best_available_title"),
        pl.col("brand_raw").first().alias("selected_brand"),
        pl.col("sale_price_extracted").first().alias("selected_price"),
        pl.col("title_quality_score").first().alias("selected_title_score"),
        pl.col("evidence_score").first().alias("evidence_score"),
        pl.col("source_url").first().alias("source_listing_urls")
    ])
    
    # Replace empty best_available_title with filename fallback so it's not totally null
    df_report = df_report.with_columns(
        pl.col("best_available_title").list.first()
    )
    
    df_report = df_report.with_columns([
        pl.when(pl.col("best_available_title").is_null() | (pl.col("best_available_title") == ""))
          .then(pl.col("canonical_product_key"))
          .otherwise(pl.col("best_available_title"))
          .alias("best_available_title")
    ])
    
    df_report = df_report.with_columns([
        pl.col("best_available_title").alias("selected_product_name")
    ])
    
    # Extract the best title to use for the canonical rows
    best_titles = df_report.select(["canonical_product_key", "best_available_title"])
    
    df = df.join(best_titles, on="canonical_product_key", how="left")
    
    # Identify the best record for each key (first one after sorting)
    # The parent will simply be the one that is first in the group.
    # We will compute `is_parent` so the pipeline can use it.
    first_records = df.group_by("canonical_product_key").agg([
        pl.col("source_observation_id").first().alias("best_source_observation_id")
    ])
    
    df = df.join(first_records, on="canonical_product_key", how="left")
    
    # Strong Evidence WTCID flag (Group Level)
    df = df.with_columns([
        (pl.col("wtcid_code").is_not_null() & (pl.col("title_quality_score") > 0) & pl.col("image_url_raw_raw").is_not_null()).alias("record_strong_wtcid_evidence")
    ])
    
    df = df.with_columns([
        pl.col("record_strong_wtcid_evidence").any().over("canonical_product_key").alias("strong_wtcid_evidence")
    ])
    
    df = df.with_columns([
        pl.when(pl.col("strong_wtcid_evidence"))
          .then(
              pl.when(pl.col("source_observation_id") == pl.col("best_source_observation_id")).then(pl.lit("CANONICAL_PRODUCT"))
              .otherwise(pl.lit("MERGED_TO_PARENT"))
          )
          .when(pl.col("title_quality_score") < 0)
          .then(pl.lit("DETERMINISTIC_NON_PRODUCT"))
          .when(pl.col("wtcid_code").is_null() & (pl.col("evidence_score") < 20))
          .then(pl.lit("DETERMINISTIC_NON_PRODUCT"))
          .when(pl.col("wtcid_code").is_null() & (pl.col("evidence_score") >= 20))
          .then(
              pl.when(pl.col("source_observation_id") == pl.col("best_source_observation_id")).then(pl.lit("REVIEW_REQUIRED"))
              .otherwise(pl.lit("EXACT_DUPLICATE"))
          )
          .when(pl.col("evidence_score") < 20)
          .then(pl.lit("REVIEW_REQUIRED"))
          .when(pl.col("source_observation_id") == pl.col("best_source_observation_id"))
          .then(pl.lit("CANONICAL_PRODUCT"))
          .otherwise(pl.lit("MERGED_TO_PARENT"))
          .alias("audit_state")
    ])

    df = df.with_columns([
        pl.when(pl.col("audit_state") == "DETERMINISTIC_NON_PRODUCT")
          .then(
              pl.when(pl.col("title_quality_score") < 0).then(pl.lit("FILENAME_ONLY_WITHOUT_PARENT"))
              .otherwise(pl.lit("LOW_EVIDENCE_SCORE_REVIEW_REQUIRED"))
          )
          .when(pl.col("audit_state") == "REVIEW_REQUIRED")
          .then(
              pl.when(pl.col("wtcid_code").is_null()).then(pl.lit("NO_WTCID_FOUND"))
              .otherwise(pl.lit("LOW_EVIDENCE_SCORE_REVIEW_REQUIRED"))
          )
          .otherwise(pl.lit(None).cast(pl.Utf8))
          .alias("review_reason"),
          
        pl.when(pl.col("audit_state") == "DETERMINISTIC_NON_PRODUCT")
          .then(pl.lit("HEURISTIC"))
          .when(pl.col("audit_state") == "REVIEW_REQUIRED")
          .then(pl.lit("HEURISTIC"))
          .when(pl.col("audit_state") == "MERGED_TO_PARENT")
          .then(pl.lit("EXACT_MATCH"))
          .otherwise(pl.lit(None).cast(pl.Utf8))
          .alias("canonicalization_method"),
          
        pl.when(pl.col("audit_state") == "DETERMINISTIC_NON_PRODUCT")
          .then(
              pl.when(pl.col("title_quality_score") < 0).then(pl.lit("Title score is negative, indicating a filename or non-product descriptor"))
              .otherwise(pl.lit("Evidence score is critically low and lacks WTCID"))
          )
          .when(pl.col("audit_state") == "REVIEW_REQUIRED")
          .then(
              pl.when(pl.col("wtcid_code").is_null()).then(pl.lit("No WTCID found, manual review required"))
              .otherwise(pl.lit("Evidence score is low, manual review required"))
          )
          .when(pl.col("audit_state") == "MERGED_TO_PARENT")
          .then(
              pl.when(pl.col("wtcid_code").is_not_null()).then(pl.lit("Merged by WTCID match"))
              .otherwise(pl.lit("Merged by title and image URL hash"))
          )
          .when(pl.col("audit_state") == "CANONICAL_PRODUCT")
          .then(
              pl.concat_str([
                  pl.lit("Selected canonical observation "),
                  pl.col("source_observation_id"),
                  pl.lit(" by exact WTCID grouping and highest canonical-title score")
              ])
          )
          .otherwise(pl.lit(None).cast(pl.Utf8))
          .alias("canonicalization_evidence")
    ])
    
    # Use best title moving forward
    df = df.with_columns([
        pl.col("best_available_title").alias("product_name_raw"),
        pl.col("best_available_title").alias("image_alt_raw")
    ])
    
    return df, df_report, None
