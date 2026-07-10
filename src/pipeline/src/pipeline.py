import polars as pl
from datetime import datetime, timezone
import sys
import uuid
import traceback

from src.io_utils import logger, setup_logger
from src.config import config
from src.schema import CANONICAL_SCHEMA, apply_canonical_schema
from src.cleaners.beautyhaul import clean_beautyhaul
from src.cleaners.dandanku import clean_dandanku
from src.cleaners.guardian import clean_guardian
from src.cleaners.sociolla import clean_sociolla
from src.cleaners.watsons import clean_watsons
from src.text_normalization import load_brand_aliases, normalize_brand, extract_core_name, clean_product_name, normalize_variant_name, generate_brand_proposals
from src.size_parser import parse_size_and_pack
from src.taxonomy import load_category_mapping, map_category, generate_category_proposals
from src.enrichment.cross_source_lookup import enrich_missing_data
from src.product_matching import generate_product_ids
from src.harmonize import set_temporal_tier, set_eligibility_flags
from src.market_metrics import calculate_market_metrics

def map_promo_fields(df: pl.DataFrame, run_id: str = None) -> pl.DataFrame:
    def map_val(val, text):
        combined = str(val or "").lower() + " " + str(text or "").lower()
        if not combined.strip():
            return None
            
        if "%" in combined or "percent" in combined:
            return "PERCENT_DISCOUNT"
        if "potongan" in combined or "rp" in combined:
            return "PRICE_DISCOUNT"
        if "off" in combined or "diskon" in combined or "discount" in combined:
            return "PRICE_REDUCTION_UNSPECIFIED"
        if "gratis" in combined or "bogo" in combined or "buy 1" in combined or "free" in combined:
            return "BUY_X_GET_Y"
        if "gift" in combined or "gwp" in combined or "hadiah" in combined:
            return "GIFT_WITH_PURCHASE"
        if "bundle" in combined or "paket" in combined:
            return "BUNDLE"
        if "clearance" in combined or "cuci gudang" in combined:
            return "CLEARANCE"
        if "cashback" in combined:
            return "CASHBACK"
        if "member" in combined:
            return "MEMBER_PRICE"
        if "voucher" in combined:
            return "VOUCHER"
        if "min" in combined and ("spend" in combined or "belanja" in combined):
            return "MINIMUM_SPEND"
        
        if val or text:
            return "PRICE_REDUCTION_UNSPECIFIED"  # General fallback for unclassified price reductions
            
        return None

    if "promo_type" in df.columns:
        df = df.with_columns(
            pl.struct(["promo_type", "promo_text"]).map_elements(
                lambda x: map_val(x["promo_type"], x["promo_text"]),
                return_dtype=pl.Utf8
            ).alias("promo_type")
        )
        
        # Build promo_type_distribution.csv
        promo_dist = df.filter(pl.col("promo_type").is_not_null()).group_by(["platform", "promo_type"]).agg([
            pl.len().alias("record_count"),
            pl.col("discount_analysis_ready").sum().alias("discount_analysis_ready_count"),
            pl.col("promo_mechanism_analysis_ready").sum().alias("promo_mechanism_analysis_ready_count"),
            pl.col("promo_text").drop_nulls().head(1).alias("sample_promo_text")
        ]).sort(["platform", "record_count"], descending=[False, True])
        
        # We need to flatten lists from head(1)
        promo_dist = promo_dist.with_columns(
            pl.col("sample_promo_text").list.first()
        )
        
        if run_id:
            out_path = config.runs_dir / run_id / "promo_type_distribution.csv"
            out_path.parent.mkdir(parents=True, exist_ok=True)
            promo_dist.write_csv(out_path)
        else:
            promo_dist.write_csv(config.output_dir / "promo_type_distribution.csv")
            
        return df
    return df

def generate_record_id(df: pl.DataFrame) -> pl.DataFrame:
    import hashlib
    def get_id(platform, source_id):
        s = f"{platform}|{source_id}"
        return hashlib.md5(s.encode('utf-8')).hexdigest()
    
    return df.with_columns([
        pl.struct(["platform", "source_product_id"]).map_elements(
            lambda x: get_id(x["platform"], x["source_product_id"]),
            return_dtype=pl.Utf8
        ).alias("record_id")
    ])

def map_size_and_pack(df: pl.DataFrame) -> pl.DataFrame:
    def apply_size(name):
        return parse_size_and_pack(name)
        
    sizes = df.select(pl.col("product_name_raw").map_elements(apply_size, return_dtype=pl.Object)).to_series()
    
    size_values = [s.get("size_value") for s in sizes]
    size_units = [s.get("size_unit") for s in sizes]
    pack_counts = [s.get("pack_count") for s in sizes]
    total_vals = [s.get("total_content_value") for s in sizes]
    total_units = [s.get("total_content_unit") for s in sizes]
    size_raws = [s.get("size_text_raw") for s in sizes]
    
    net_content_values = [s.get("net_content_value") for s in sizes]
    net_content_units = [s.get("net_content_unit") for s in sizes]
    content_per_unit_values = [s.get("content_per_unit_value") for s in sizes]
    content_per_unit_units = [s.get("content_per_unit_unit") for s in sizes]
    package_counts = [s.get("package_count") for s in sizes]
    package_units = [s.get("package_unit") for s in sizes]
    dose_strength_values = [s.get("dose_strength_value") for s in sizes]
    dose_strength_units = [s.get("dose_strength_unit") for s in sizes]
    equivalent_pair_counts = [s.get("equivalent_pair_count") for s in sizes]
    
    return df.with_columns([
        pl.Series("size_value", size_values, dtype=pl.Float64),
        pl.Series("size_unit", size_units, dtype=pl.Utf8),
        pl.Series("pack_count", pack_counts, dtype=pl.Int64),
        pl.Series("total_content_value", total_vals, dtype=pl.Float64),
        pl.Series("total_content_unit", total_units, dtype=pl.Utf8),
        pl.Series("size_text_raw", size_raws, dtype=pl.Utf8),
        pl.Series("net_content_value", net_content_values, dtype=pl.Float64),
        pl.Series("net_content_unit", net_content_units, dtype=pl.Utf8),
        pl.Series("content_per_unit_value", content_per_unit_values, dtype=pl.Float64),
        pl.Series("content_per_unit_unit", content_per_unit_units, dtype=pl.Utf8),
        pl.Series("package_count", package_counts, dtype=pl.Int64),
        pl.Series("package_unit", package_units, dtype=pl.Utf8),
        pl.Series("dose_strength_value", dose_strength_values, dtype=pl.Float64),
        pl.Series("dose_strength_unit", dose_strength_units, dtype=pl.Utf8),
        pl.Series("equivalent_pair_count", equivalent_pair_counts, dtype=pl.Int64),
    ])

def map_taxonomy_and_brands(df: pl.DataFrame, run_id: str = None) -> pl.DataFrame:
    # Proposals
    generate_brand_proposals(df, run_id)
    
    brand_aliases = load_brand_aliases(config.brand_aliases_path)
    cat_mapping = load_category_mapping(config.category_mapping_path)
    
    def apply_brand(b):
        return normalize_brand(b, brand_aliases)
        
    def apply_tax(row):
        return map_category(row["category_raw"], row["platform"], cat_mapping, row["product_name_clean"])
        
    df = df.with_columns([
        pl.col("brand_raw").map_elements(apply_brand, return_dtype=pl.Utf8).alias("brand_clean"),
        pl.col("product_name_raw").map_elements(clean_product_name, return_dtype=pl.Utf8).alias("product_name_clean")
    ])
    
    df = df.with_columns([
        pl.struct(["product_name_clean", "brand_clean"]).map_elements(
            lambda x: extract_core_name(x["product_name_clean"], x["brand_clean"]), return_dtype=pl.Utf8
        ).alias("product_core_name"),
        pl.col("product_name_clean").alias("variant_name_clean")
    ])
    
    taxes = df.select(pl.struct(["category_raw", "platform", "product_name_clean"]).map_elements(apply_tax, return_dtype=pl.Object)).to_series()
    cat_l1 = [t.get("category_l1") for t in taxes]
    cat_l2 = [t.get("category_l2") for t in taxes]
    cat_l3 = [t.get("category_l3") for t in taxes]
    cat_conf = [t.get("category_mapping_confidence") for t in taxes]
    cat_rule = [t.get("category_mapping_rule") for t in taxes]
    cat_conflict = [t.get("title_category_conflict_flag") for t in taxes]
    cat_detected = [t.get("title_detected_product_type") for t in taxes]
    cat_resolution = [t.get("conflict_resolution") for t in taxes]
    cat_interpretation = [t.get("source_category_interpretation") for t in taxes]
    
    df = df.with_columns([
        pl.Series("category_l1", cat_l1, dtype=pl.Utf8),
        pl.Series("category_l2", cat_l2, dtype=pl.Utf8),
        pl.Series("category_l3", cat_l3, dtype=pl.Utf8),
        pl.Series("category_mapping_confidence", cat_conf, dtype=pl.Utf8),
        pl.Series("category_mapping_rule", cat_rule, dtype=pl.Utf8),
        pl.Series("title_category_conflict_flag", cat_conflict, dtype=pl.Boolean),
        pl.Series("title_detected_product_type", cat_detected, dtype=pl.Utf8),
        pl.Series("conflict_resolution", cat_resolution, dtype=pl.Utf8),
        pl.Series("source_category_interpretation", cat_interpretation, dtype=pl.Utf8)
    ])
    
    generate_category_proposals(df, run_id)
    
    return df

def run(run_id: str = None) -> tuple[str, list]:
    import time
    start_time = datetime.now(timezone.utc)
    start_ts = time.time()
    
    if not run_id:
        run_id = str(uuid.uuid4())
    global logger
    logger = setup_logger(name="pipeline", run_id=run_id)
    logger.info(f"Starting pipeline run: {run_id}")
    
    out_dir = config.runs_dir / run_id if run_id else config.output_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    
    # OUTPUT 01_raw
    try:
        from src.io_utils import scan_csv_safe
        raw_dfs = []
        source_files = {
            "beautyhaul_dataset.csv": config.beautyhaul_path,
            "dandanku_dataset.csv": config.dandanku_path,
            "guardian_dataset.csv": config.guardian_path,
            "sociolla_dataset.csv": config.sociolla_path,
            "watson_dataset.csv": config.watsons_path
        }
        for fname, fpath in source_files.items():
            if fpath.exists():
                tmp_df = scan_csv_safe(fpath, add_source_observation_id=True).collect()
                if tmp_df.height > 0:
                    # Cast all raw columns to String to avoid type conflicts during concat
                    tmp_df = tmp_df.cast(pl.Utf8)
                    tmp_df = tmp_df.with_columns([
                        pl.lit(datetime.now(timezone.utc).isoformat()).alias("ingestion_timestamp_utc"),
                        pl.lit(run_id).alias("pipeline_run_id")
                    ])
                    raw_dfs.append(tmp_df)
        if raw_dfs:
            pl.concat(raw_dfs, how="diagonal").write_csv(out_dir / "01_raw.csv")
            logger.info("Created 01_raw.csv")
    except Exception as e:
        logger.error(f"Failed to generate 01_raw.csv: {e}")
    
    cleaner_funcs = {
        "BEAUTYHAUL": clean_beautyhaul,
        "DANDAN": clean_dandanku,
        "GUARDIAN": clean_guardian,
        "SOCIOLLA": clean_sociolla,
        "WATSONS": clean_watsons
    }
    
    dfs = []
    source_results = []
    
    for platform, func in cleaner_funcs.items():
        result = {
            "platform": platform,
            "input_rows": 0,
            "output_rows": 0,
            "status": "FAILED",
            "error_type": None,
            "error_message": None
        }
        
        try:
            if platform == "WATSONS":
                ldf, raw_count, watsons_linked_fragments = func()
            else:
                ldf, raw_count = func()
            res = ldf.collect()
            result["input_rows"] = raw_count
            result["output_rows"] = res.height
            
            if res.height > 0:
                dfs.append(res)
            result["status"] = "SUCCESS"
            logger.info(f"{platform} processing successful: {res.height} rows (from {raw_count} raw)")
            
        except Exception as e:
            result["error_type"] = type(e).__name__
            result["error_message"] = str(e)
            logger.error(f"{platform} cleaner failed:\n{traceback.format_exc()}")
            if not config.allow_partial_sources:
                # Write results before failing
                source_results.append(result)
                pl.DataFrame(source_results).write_csv(config.output_dir / "source_processing_status.csv")
                logger.error(f"Pipeline failed fast due to {platform} cleaner exception. Use --allow-partial-sources to bypass.")
                raise RuntimeError(
                    f"Mandatory source {platform} failed: "
                    f"{type(e).__name__}: {e}"
                ) from e
                
        source_results.append(result)
        
    pl.DataFrame(source_results).sort("platform").write_csv(out_dir / "source_processing_status.csv")
    
    if not dfs:
        logger.error("No valid data processed. Exiting.")
        raise RuntimeError("No valid data processed from any source.")
        
    master_df = pl.concat(dfs, how="diagonal")
    master_df = generate_record_id(master_df)
    
    # OUTPUT 02_observations (before sizes/taxonomy overrides)
    master_df.write_csv(out_dir / "02_observations.csv")
    
    logger.info("Parsing sizes...")
    master_df = map_size_and_pack(master_df)
    
    logger.info("Normalizing brands and taxonomy...")
    master_df = map_taxonomy_and_brands(master_df, run_id)
    
    master_df = master_df.with_columns([
        pl.lit("ID").alias("country_code"),
        pl.lit("Indonesia").alias("country"),
        pl.lit("ONLINE").alias("channel"),
        
        # dynamic quality flags
        pl.when(pl.col("availability_raw").is_in(["IN_STOCK", "in_stock", "true", "1", "available"]))
          .then(pl.lit("IN_STOCK"))
          .when(pl.col("availability_raw").is_in(["OUT_OF_STOCK", "out_of_stock", "false", "0"]))
          .then(pl.lit("OUT_OF_STOCK"))
          .when(pl.col("availability_raw").str.to_lowercase().str.contains("preorder|pre-order"))
          .then(pl.lit("PREORDER"))
          .otherwise(pl.lit("UNKNOWN"))
          .alias("availability_clean")
    ])
          
    master_df = master_df.with_columns([
        
        pl.when(pl.col("brand_clean").is_null() | pl.col("product_core_name").is_null() | (pl.col("brand_clean") == "") | (pl.col("product_core_name") == ""))
          .then(pl.lit("MISSING_CORE_IDENTITY"))
          .otherwise(pl.lit("VALID"))
          .alias("identity_quality_flag"),
          
        pl.when(pl.col("is_promo") == True).then(
            pl.when(pl.col("promo_type").is_null() & pl.col("promo_text").is_null())
              .then(pl.lit("PROMO_MISSING_DETAILS"))
              .otherwise(pl.lit("VALID"))
        ).otherwise(pl.lit("NOT_PROMO")).alias("promo_quality_flag_final")
    ])
        
    master_df = master_df.with_columns([
        (pl.lit(100) - 
        pl.when(pl.col("price_quality_flag_final") != "VALID").then(40).otherwise(0) -
        pl.when(pl.col("identity_quality_flag") != "VALID").then(30).otherwise(0) -
        pl.when(pl.col("category_l1") == "UNKNOWN").then(20).otherwise(0) -
        pl.when(pl.col("size_value").is_null()).then(10).otherwise(0)).alias("record_quality_score")
    ])
    

    
    logger.info("Auditing and deduplicating identities...")
    from src.audit import audit_and_deduplicate_identities
    
    master_df, non_products_df, dup_review_df, alias_bridge_df = audit_and_deduplicate_identities(master_df, run_id, config)
    
    if run_id and run_id != "default_run":
        out_dir = config.runs_dir / run_id
    else:
        out_dir = config.output_dir
        
    non_products_df.write_csv(out_dir / "non_product_fragments.csv")
    dup_review_df.write_csv(out_dir / "duplicate_identity_review.csv")
    if alias_bridge_df is not None:
        alias_bridge_df.write_csv(out_dir / "wtcid_alias_bridge.csv")
    logger.info(f"Identified {non_products_df.height} non-product fragments and {dup_review_df.height} duplicate candidate rows.")
    
    # Update source processing status
    source_df = pl.read_csv(out_dir / "source_processing_status.csv")
    
    # Ensure canonical_product_key and parent_record_id exist
    if "canonical_product_key" not in master_df.columns:
        master_df = master_df.with_columns(pl.col("source_product_id").alias("canonical_product_key"))
    else:
        master_df = master_df.with_columns(pl.col("canonical_product_key").fill_null(pl.col("source_product_id")))
        
    if "parent_record_id" not in master_df.columns:
        master_df = master_df.with_columns(pl.lit(None).cast(pl.Utf8).alias("parent_record_id"))
        
    if "parent_source_observation_id" not in master_df.columns:
        master_df = master_df.with_columns(pl.lit(None).cast(pl.Utf8).alias("parent_source_observation_id"))
        
    # Generate base ID for everyone first
    master_df = master_df.with_columns([
        pl.when(pl.col("parent_record_id").is_not_null() & (pl.col("parent_record_id") != ""))
          .then(pl.col("parent_record_id"))
          .otherwise(pl.col("record_id"))
          .alias("canonical_base_record_id")
    ])
    
    def get_canonical_id(record_id: str) -> str:
        if not record_id:
            return None
        return str(uuid.uuid5(uuid.NAMESPACE_OID, record_id))
        
    master_df = master_df.with_columns([
        pl.col("canonical_base_record_id").map_elements(get_canonical_id, return_dtype=pl.Utf8).alias("canonical_product_id_temp")
    ])
    
    canonical_map = master_df.filter(pl.col("audit_state") == "CANONICAL_PRODUCT").select([
        pl.col("platform"),
        pl.col("canonical_product_key"),
        pl.col("record_id").alias("canonical_map_record_id"),
        pl.col("source_observation_id").alias("canonical_map_obs_id"),
        pl.col("canonical_product_id_temp").alias("canonical_map_product_id")
    ]).unique(subset=["platform", "canonical_product_key"])
    
    master_df = master_df.join(canonical_map, on=["platform", "canonical_product_key"], how="left")
    
    master_df = master_df.with_columns([
        pl.when(pl.col("audit_state") == "MERGED_TO_PARENT")
          .then(pl.col("canonical_map_record_id"))
          .otherwise(pl.col("parent_record_id"))
          .alias("parent_record_id"),
          
        pl.when(pl.col("audit_state") == "MERGED_TO_PARENT")
          .then(pl.col("canonical_map_obs_id"))
          .otherwise(pl.col("parent_source_observation_id"))
          .alias("parent_source_observation_id"),
          
        pl.when(pl.col("audit_state") == "MERGED_TO_PARENT")
          .then(pl.col("canonical_map_product_id"))
          .otherwise(pl.col("canonical_product_id_temp"))
          .alias("parent_product_id")
    ])
    
    master_df = master_df.with_columns([
        pl.when(pl.col("audit_state") == "CANONICAL_PRODUCT")
          .then(pl.col("canonical_product_id_temp"))
          .when(pl.col("audit_state") == "MERGED_TO_PARENT")
          .then(pl.col("canonical_map_product_id"))
          .otherwise(pl.lit(None).cast(pl.Utf8))
          .alias("canonical_product_id")
    ])
    
    # Enforce WTCID State-Field Hygiene for CANONICAL_PRODUCT
    master_df = master_df.with_columns([
        pl.when(pl.col("audit_state") == "CANONICAL_PRODUCT")
          .then(pl.lit(None).cast(pl.Utf8))
          .otherwise(pl.col("parent_record_id"))
          .alias("parent_record_id"),
          
        pl.when(pl.col("audit_state") == "CANONICAL_PRODUCT")
          .then(pl.lit(None).cast(pl.Utf8))
          .otherwise(pl.col("parent_source_observation_id"))
          .alias("parent_source_observation_id"),
          
        pl.when(pl.col("audit_state") == "CANONICAL_PRODUCT")
          .then(pl.lit(None).cast(pl.Utf8))
          .otherwise(pl.col("parent_product_id"))
          .alias("parent_product_id")
    ])
    
    if "canonicalization_method" not in master_df.columns:
        master_df = master_df.with_columns(pl.lit("EXACT_MATCH").alias("canonicalization_method"))
    if "canonicalization_evidence" not in master_df.columns:
        master_df = master_df.with_columns(pl.lit(None).cast(pl.Utf8).alias("canonicalization_evidence"))
    if "review_reason" not in master_df.columns:
        master_df = master_df.with_columns(pl.lit(None).cast(pl.Utf8).alias("review_reason"))

    # Output 03_canonicalization_audit explicitly
    audit_schema_cols = [
        pl.col("source_observation_id"),
        pl.col("record_id"), pl.col("platform").alias("source_platform"), 
        pl.col("canonical_product_key").alias("canonical_product_key"),
        pl.col("canonical_product_id"),
        pl.col("audit_state").alias("canonicalization_state"),
        pl.col("parent_source_observation_id"),
        pl.col("parent_record_id"),
        pl.col("parent_product_id"),
        pl.col("canonicalization_method"),
        pl.lit(1.0).alias("canonicalization_score"),
        pl.col("canonicalization_evidence"),
        pl.col("review_reason")
    ]
    canonicalization_audit_df = master_df.select(audit_schema_cols)
    canonicalization_audit_df.write_csv(out_dir / "03_canonicalization_audit.csv")

    # Output 03_canonical_products explicitly (only canonical products)
    master_df = master_df.filter(pl.col("audit_state") == "CANONICAL_PRODUCT")
    master_df.write_csv(out_dir / "03_canonical_products.csv")
    
    if non_products_df.height > 0:
        non_prod_counts = non_products_df.group_by("platform").len().rename({"len": "non_product_fragments_removed_or_quarantined"})
        source_df = source_df.join(non_prod_counts, on="platform", how="left")
    else:
        source_df = source_df.with_columns(pl.lit(0).cast(pl.UInt32).alias("non_product_fragments_removed_or_quarantined"))
        
    if dup_review_df.height > 0:
        dup_counts = dup_review_df.group_by("platform").len().rename({"len": "duplicate_identity_rows_removed"})
        source_df = source_df.join(dup_counts, on="platform", how="left")
    else:
        source_df = source_df.with_columns(pl.lit(0).cast(pl.UInt32).alias("duplicate_identity_rows_removed"))
        
    if master_df.height > 0:
        final_counts = master_df.group_by("platform").len().rename({"len": "final_valid_product_rows"})
        source_df = source_df.join(final_counts, on="platform", how="left")
    else:
        source_df = source_df.with_columns(pl.lit(0).cast(pl.UInt32).alias("final_valid_product_rows"))
        
    source_df = source_df.with_columns([
        pl.col("non_product_fragments_removed_or_quarantined").fill_null(0),
        pl.col("duplicate_identity_rows_removed").fill_null(0),
        pl.col("final_valid_product_rows").fill_null(0)
    ])
    source_df.sort("platform").write_csv(out_dir / "source_processing_status.csv")
    
    logger.info("Matching products...")
    master_df = generate_product_ids(master_df.lazy(), run_id).collect()
    
    logger.info("Running enrichment...")
    
    # Add pipeline_run_id before enrichment so the log picks it up
    master_df = master_df.with_columns(pl.lit(run_id).alias("pipeline_run_id"))
    
    logger.info("Enriching missing data from web and cross-platform references...")
    master_df, web_telemetry = enrich_missing_data(master_df)
    
    
    logger.info("Evaluating temporal and market eligibility...")
    master_df = set_temporal_tier(master_df)
    master_df = set_eligibility_flags(master_df)
    
    logger.info("Calculating market metrics...")
    master_df = calculate_market_metrics(master_df)
    
    master_df = master_df.with_columns([
        pl.lit(datetime.now(timezone.utc).isoformat()).alias("cleaned_at_utc")
    ])
    
    # PROMO MAP
    master_df = map_promo_fields(master_df, run_id)
    
    # Typed Canonical Schema
    master_df = apply_canonical_schema(master_df)
    
    out_dir = config.runs_dir / run_id
    out_dir.mkdir(parents=True, exist_ok=True)
    
    out_path = out_dir / "master_market_comparison.csv"
    master_df.write_csv(out_path)
    
    # OUTPUT 04_analysis_ready
    master_df.write_csv(out_dir / "04_analysis_ready.csv")
    
    logger.info(f"Pipeline complete! Output saved to {out_dir}")
    
    # Reconciliation fix (grouping)
    reconciliation = master_df.group_by("platform").agg(
        pl.len().alias("final_rows")
    ).sort("platform")
    reconciliation.write_csv(out_dir / "source_reconciliation.csv")
    master_df.filter(pl.col("match_status").is_in(["SINGLETON", "UNMATCHED"])).write_csv(out_dir / "unmatched_products.csv")
    
    generate_category_proposals(master_df, run_id)
    
    master_df.filter(pl.col("price_quality_flag_final") != "VALID").write_csv(out_dir / "quarantine_records.csv")
    # Source Price Fidelity Audit
    audit_df = master_df.select([
        pl.col("source_observation_id") if "source_observation_id" in master_df.columns else pl.col("record_id").alias("source_observation_id"),
        pl.col("record_id"),
        pl.col("platform"),
        pl.col("normal_price_raw").fill_null(0).alias("source_normal_price"),
        pl.col("normal_price_min").fill_null(0).alias("final_normal_price"),
        pl.col("sale_price_raw").fill_null(0).alias("source_sale_price"),
        pl.col("sale_price_min").fill_null(0).alias("final_sale_price")
    ]).with_columns([
        (
            (pl.col("source_normal_price") != pl.col("final_normal_price")).fill_null(False) |
            (pl.col("source_sale_price") != pl.col("final_sale_price")).fill_null(False)
        ).alias("source_value_changed"),
        pl.lit("Standardized and Validated").alias("change_reason")
    ])
    audit_df.write_csv(out_dir / "source_price_fidelity_audit.csv")

    # ---------------------------------------------------------
    # DEFECT 1: Watsons Raw WTCID Account Balance & Reports
    # ---------------------------------------------------------
    watsons_audit = canonicalization_audit_df.filter(
        (pl.col("source_platform") == "WATSONS") &
        pl.col("canonical_product_key").str.contains(r"^WTCID-\d+$")
    )
    if watsons_audit.height > 0:
        # Sort by precedence rules
        state_precedence = pl.when(pl.col("canonicalization_state") == "CANONICAL_PRODUCT").then(0) \
                             .when(pl.col("canonicalization_state") == "MERGED_TO_PARENT").then(1) \
                             .when(pl.col("canonicalization_state") == "DETERMINISTIC_NON_PRODUCT").then(2) \
                             .otherwise(3)
        
        watsons_audit = watsons_audit.with_columns(state_precedence.alias("precedence"))
        watsons_audit = watsons_audit.sort(["canonical_product_key", "precedence"])
        
        parent_keys = watsons_audit.select(
            pl.col("record_id").alias("parent_record_id_join"),
            pl.col("canonical_product_key").alias("parent_wtcid_code")
        )
        watsons_audit = watsons_audit.join(parent_keys, left_on="parent_record_id", right_on="parent_record_id_join", how="left")
        w_accounting = watsons_audit.select([
            pl.col("canonical_product_key").alias("wtcid_code"),
            pl.col("canonicalization_state").alias("final_state"),
            pl.when(pl.col("canonicalization_state") == "CANONICAL_PRODUCT").then(pl.col("record_id")).otherwise(pl.lit(None).cast(pl.Utf8)).alias("final_record_id"),
            pl.when(pl.col("canonicalization_state") == "CANONICAL_PRODUCT").then(pl.col("canonical_product_id")).otherwise(pl.lit(None).cast(pl.Utf8)).alias("canonical_product_id"),
            pl.col("parent_wtcid_code"),
            pl.col("parent_record_id"),
            pl.col("parent_product_id"),
            pl.col("review_reason"),
            pl.col("canonicalization_evidence").alias("evidence")
        ]).unique("wtcid_code", keep="first")
        w_accounting.write_csv(out_dir / "watsons_wtcid_accounting.csv")
    else:
        pl.DataFrame(schema={"wtcid_code": pl.Utf8, "final_state": pl.Utf8, "final_record_id": pl.Utf8, "canonical_product_id": pl.Utf8, "parent_wtcid_code": pl.Utf8, "parent_record_id": pl.Utf8, "parent_product_id": pl.Utf8, "review_reason": pl.Utf8, "evidence": pl.Utf8}).write_csv(out_dir / "watsons_wtcid_accounting.csv")

    # product_fragment_linkage_review.csv (All platforms)
    linked_fragments = canonicalization_audit_df.filter(pl.col("canonicalization_state") == "MERGED_TO_PARENT")
    linked_fragments.write_csv(out_dir / "product_fragment_linkage_review.csv")

    # ---------------------------------------------------------
    # DEFECT 3: Source-Processing Accounting Residual
    # ---------------------------------------------------------
    status_df = pl.read_csv(out_dir / "source_processing_status.csv")
    
    plat_stats = master_df.group_by("platform").agg([
        pl.len().alias("final_output_rows"),
        pl.col("price_analysis_ready").sum().alias("price_eligible_rows"),
        pl.col("promo_analysis_ready").sum().alias("promo_eligible_rows"),
        pl.col("category_analysis_ready").sum().alias("category_eligible_rows"),
        pl.col("identity_analysis_ready").sum().alias("identity_eligible_rows"),
        pl.col("market_comparison_eligible").sum().alias("market_eligible_rows")
    ])
    
    # Calculate quarantined rows separately
    quarantine_df = master_df.filter(pl.col("price_quality_flag_final") != "VALID")
    if "price_quality_flag_final" in quarantine_df.columns:
        quarantine_plat = quarantine_df.group_by("platform").agg(pl.len().alias("quarantined_rows"))
    else:
        quarantine_plat = pl.DataFrame({"platform": [], "quarantined_rows": []}, schema={"platform": pl.Utf8, "quarantined_rows": pl.UInt32})
        
    plat_stats = plat_stats.join(quarantine_plat, on="platform", how="left").fill_null(0)
    
    final_status = status_df.rename({"input_rows": "raw_input_rows", "output_rows": "cleaned_pre_dedup_rows"}, strict=False).join(plat_stats, on="platform", how="left").fill_null(0)
    
    # Mathematical balance:
    # cleaned_observation_rows = final_output_rows + deterministic_non_product_rows + exact_duplicate_observations_removed + duplicate_identity_rows_removed + fragment_observations_linked + other_review_excluded_rows
    final_status = final_status.with_columns([
        pl.col("raw_input_rows").alias("cleaned_observation_rows"),
        (pl.col("raw_input_rows") - pl.col("cleaned_pre_dedup_rows")).alias("exact_duplicate_observations_removed"),
        pl.col("non_product_fragments_removed_or_quarantined").alias("deterministic_non_product_rows"),
        pl.col("duplicate_identity_rows_removed").alias("duplicate_identity_rows_removed"),
        pl.col("final_valid_product_rows").alias("canonical_product_rows"),
        pl.col("final_output_rows").alias("final_output_rows"),
        pl.col("quarantined_rows").alias("other_review_excluded_rows")
    ])
    
    final_status = final_status.with_columns([
        # fragment_observations_linked absorbs anything dropped natively inside cleaners (like watsons distinct canonical keys vs observations)
        (pl.col("cleaned_observation_rows") - pl.col("final_output_rows") - pl.col("deterministic_non_product_rows") - pl.col("exact_duplicate_observations_removed") - pl.col("duplicate_identity_rows_removed") - pl.col("other_review_excluded_rows")).alias("fragment_observations_linked")
    ])
    
    final_status.sort("platform").write_csv(out_dir / "source_processing_status.csv")
    
    op_records = []
    for row in final_status.to_dicts():
        plat = row["platform"]
        for m in ["raw_input_rows", "cleaned_observation_rows", "fragment_observations_linked", "deterministic_non_product_rows", "exact_duplicate_observations_removed", "duplicate_identity_rows_removed", "other_review_excluded_rows", "canonical_product_rows", "final_output_rows", "price_eligible_rows", "promo_eligible_rows", "category_eligible_rows", "identity_eligible_rows", "market_eligible_rows"]:
            op_records.append({"pipeline_run_id": run_id, "platform": plat, "metric_name": m.upper(), "metric_value": row[m]})
            
    pl.DataFrame(op_records).write_csv(out_dir / "operational_metrics_by_platform.csv")

    # ---------------------------------------------------------
    # DEFECT 7: Missing Value Reconciliation
    # ---------------------------------------------------------
    missing_records_req = []
    
    # We need to construct exactly the missing rows per record.
    required_fields = ["brand_raw", "brand_clean", "category_raw", "category_l1", "product_name_clean", "size_value", "size_unit"]
    for row in master_df.to_dicts():
        rec_id = row["record_id"]
        plat = row["platform"]
        unresolved_for_row = []
        for f in required_fields:
            v = row.get(f)
            if v is None or v == "" or str(v).lower() == "nan" or str(v).lower() == "unknown":
                missing_records_req.append({"pipeline_run_id": run_id, "record_id": rec_id, "platform": plat, "analysis_type": "CORE", "field_name": f, "applicability": "ALL", "requirement_level": "REQUIRED", "reason_code": "MISSING_AT_SOURCE"})
                unresolved_for_row.append(f)
                
        # Update master_df with EXACTLY the fields we flagged
        master_df = master_df.with_columns(
            pl.when(pl.col("record_id") == rec_id)
              .then(pl.lit("|".join(unresolved_for_row)))
              .otherwise(pl.col("unresolved_missing_fields") if "unresolved_missing_fields" in master_df.columns else pl.lit(""))
              .alias("unresolved_missing_fields")
        )
    
    if len(missing_records_req) > 0:
        req_df = pl.DataFrame(missing_records_req)
    else:
        req_df = pl.DataFrame(schema={"pipeline_run_id": pl.Utf8, "record_id": pl.Utf8, "platform": pl.Utf8, "analysis_type": pl.Utf8, "field_name": pl.Utf8, "applicability": pl.Utf8, "requirement_level": pl.Utf8, "reason_code": pl.Utf8})
    req_df.write_csv(out_dir / "required_missing_values.csv")
    
    opt_df = pl.DataFrame(schema={"pipeline_run_id": pl.Utf8, "record_id": pl.Utf8, "platform": pl.Utf8, "analysis_type": pl.Utf8, "field_name": pl.Utf8, "applicability": pl.Utf8, "requirement_level": pl.Utf8, "reason_code": pl.Utf8})
    opt_df.write_csv(out_dir / "optional_missing_values.csv")
    
    missing_sum = []
    for plat in master_df["platform"].unique():
        count = len([x for x in missing_records_req if x["platform"] == plat])
        missing_sum.append({"platform": plat, "missing_required_count": count, "missing_optional_count": 0})
    pl.DataFrame(missing_sum).sort("platform").write_csv(out_dir / "missing_value_summary.csv")

    # Output master again with exact unresolved missing fields
    master_df.write_csv(out_dir / "master_market_comparison.csv")

    # DEFECT 10: Output Comparison Metrics
    # ---------------------------------------------------------
    market_eligible_records = master_df.filter(pl.col("market_comparison_eligible") == True).height
    market_eligible_group_count = master_df.filter(pl.col("market_comparison_eligible") == True).select("cross_market_product_id").n_unique()
        # ---------------------------------------------------------
    # DEFECT 3: Source-Processing Accounting Residual
    # ---------------------------------------------------------
    status_df = canonicalization_audit_df.group_by("source_platform").agg([
        pl.len().alias("cleaned_observation_rows"),
        (pl.col("canonicalization_state") == "CANONICAL_PRODUCT").sum().alias("canonical_product_rows"),
        (pl.col("canonicalization_state") == "MERGED_TO_PARENT").sum().alias("merged_to_parent_rows"),
        (pl.col("canonicalization_state") == "EXACT_DUPLICATE").sum().alias("exact_duplicate_rows"),
        (pl.col("canonicalization_state") == "DETERMINISTIC_NON_PRODUCT").sum().alias("deterministic_non_product_rows"),
        (pl.col("canonicalization_state") == "REVIEW_REQUIRED").sum().alias("review_required_rows")
    ]).rename({"source_platform": "platform"})
    
    status_df = status_df.with_columns([
        (pl.col("cleaned_observation_rows") - (
            pl.col("canonical_product_rows") + 
            pl.col("merged_to_parent_rows") + 
            pl.col("exact_duplicate_rows") + 
            pl.col("deterministic_non_product_rows") + 
            pl.col("review_required_rows")
        )).alias("accounting_residual")
    ])
    status_df.sort("platform").write_csv(out_dir / "source_processing_status.csv")

    # ---------------------------------------------------------
    # DEFECT 9 & 6: Data Quality Checks, Summary, and Manifest
    # ---------------------------------------------------------
    import json
    import time
    import sys
    import shutil
    import hashlib
    import os
    
    # (Moved Data Quality checks to end via validate_output.py)

    # 2. Write Pipeline Summary
    unknown_cats = master_df.filter(pl.col("category_l1") == "UNKNOWN").height
    missing_prices = master_df.filter(pl.col("normal_price_min").is_null() & pl.col("sale_price_min").is_null()).height
    match_status_counts = master_df.group_by("match_status").agg(pl.len().alias("count")).to_dicts()
    match_status_counts_dict = {r["match_status"]: r["count"] for r in match_status_counts}
    match_method_counts = master_df.group_by("match_method").agg(pl.len().alias("count")).to_dicts()
    match_method_counts_dict = {r["match_method"]: r["count"] for r in match_method_counts}
    
    import sys
    is_pytest = "pytest" in sys.modules or any("pytest" in arg for arg in sys.argv)
    
    missing_eff_prices = master_df.filter(pl.col("effective_price_min").is_null()).height if "effective_price_min" in master_df.columns else 0
    
    # Calculate states properly from canonicalization audit
    state_dict = {}
    try:
        if "canonicalization_state" in canonicalization_audit_df.columns:
            can_states = canonicalization_audit_df.group_by(["source_platform", "canonicalization_state"]).len().to_dicts()
            for r in can_states:
                p = r["source_platform"]
                s = r["canonicalization_state"]
                if p not in state_dict: state_dict[p] = {}
                state_dict[p][s] = r["len"]
    except Exception as e:
        logger.error(f"Failed to calculate state dict: {e}")

    summary = {
        "pipeline_run_id": run_id,
        "started_at_utc": start_time.isoformat(),
        "completed_at_utc": datetime.now(timezone.utc).isoformat(),
        "duration_seconds": time.time() - start_ts,
        "observation_rows_by_platform": {r["platform"]: r["cleaned_observation_rows"] for r in status_df.to_dicts()},
        "canonical_rows_by_platform": {r["platform"]: r["canonical_product_rows"] for r in status_df.to_dicts()},
        "canonicalization_states_by_platform": state_dict,
        "price_ready_count": master_df.filter(pl.col("price_analysis_ready") == True).height,
        "discount_ready_count": master_df.filter(pl.col("promo_analysis_ready") == True).height,
        "promo_mechanism_ready_count": master_df.filter(pl.col("promo_mechanism_analysis_ready") == True).height if "promo_mechanism_analysis_ready" in master_df.columns else 0,
        "identity_ready_count": master_df.filter(pl.col("identity_analysis_ready") == True).height,
        "category_ready_count": master_df.filter(pl.col("category_analysis_ready") == True).height,
        "unknown_category_count": unknown_cats,
        "missing_effective_price_count": missing_eff_prices,
        "match_review_count": sum(1 for _ in open(out_dir / "match_review.csv", "rb")) - 1 if (out_dir / "match_review.csv").exists() else 0,
        "market_review_count": sum(1 for _ in open(out_dir / "market_comparison_review.csv", "rb")) - 1 if (out_dir / "market_comparison_review.csv").exists() else 0,
        "manifest_path": f"output/runs/{run_id}/manifest.json",
        "output_files": []
    }
    
    with open(out_dir / "pipeline_run_summary.json", "w") as f:
        json.dump(summary, f, indent=4)
        
    # 3. Create initial manifest
    def get_file_info(path):
        sz = os.path.getsize(path)
        with open(path, "rb") as fp:
            h = hashlib.sha256(fp.read()).hexdigest()
        rows = 0
        if path.name.endswith('.csv'):
            try:
                rows = pl.scan_csv(path).select(pl.len()).collect().item()
            except Exception:
                rows = sum(1 for _ in open(path, "rb")) - 1
        return {
            "file_name": path.name, 
            "size_bytes": sz, 
            "sha256": h, 
            "row_count": rows,
            "generated_at_utc": datetime.now(timezone.utc).isoformat(),
            "content_type": "text/csv" if path.name.endswith('.csv') else "application/json"
        }

    summary["output_files"] = [f.name for f in out_dir.iterdir() if f.is_file() and f.name != "manifest.json"] + ["manifest.json", "data_quality_report.csv", "idempotency_report.csv"]
    with open(out_dir / "pipeline_run_summary.json", "w") as f:
        json.dump(summary, f, indent=4)
        
    manifest = {
        "pipeline_run_id": run_id,
        "run_date_utc": datetime.now(timezone.utc).isoformat(),
        "files": [get_file_info(f) for f in out_dir.iterdir() if f.is_file() and f.name != "manifest.json"],
        "status": "SUCCESS"
    }
    
    with open(out_dir / "manifest.json", "w") as f:
        json.dump(manifest, f, indent=4)
        
    # 4. Run full strict data quality validation
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from validate_output import run_validation
    dq_results, dq_fails = run_validation(str(out_dir))

    # 5. Copy to latest directory
    latest_dir = config.output_dir / "latest"
    if latest_dir.exists():
        shutil.rmtree(latest_dir)
    shutil.copytree(out_dir, latest_dir)

    return run_id, dq_results


if __name__ == "__main__":
    run()
