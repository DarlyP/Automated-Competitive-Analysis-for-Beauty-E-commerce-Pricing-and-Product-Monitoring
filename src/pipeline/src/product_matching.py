import polars as pl
from rapidfuzz import fuzz
import hashlib

REQUIRED_MATCH_COLUMNS = {
    "record_id",
    "platform",
    "brand_clean",
    "product_core_name",
    "variant_name_clean",
    "size_value",
    "size_unit",
    "pack_count",
    "sku",
    "category_l1",
}

def validate_match_rows(rows: list[dict]) -> None:
    scalar_fields = {
        "record_id",
        "product_family_id",
        "cross_market_product_id",
        "match_status",
        "match_method",
        "match_score",
        "matched_platform_count",
    }

    for row_index, row in enumerate(rows):
        for field in scalar_fields:
            value = row.get(field)

            if isinstance(value, (list, tuple, set, dict)):
                raise TypeError(
                    "Non-scalar matching value detected: "
                    f"row_index={row_index}, "
                    f"record_id={row.get('record_id')!r}, "
                    f"field={field!r}, "
                    f"value={value!r}, "
                    f"value_type={type(value).__name__}"
                )

def generate_product_ids(df: pl.LazyFrame, run_id: str = None) -> pl.LazyFrame:
    available = set(df.collect_schema().names())
    missing = REQUIRED_MATCH_COLUMNS - available
    if missing:
        raise ValueError(
            f"Missing required product-matching columns: {sorted(missing)}"
        )

    needed_cols = sorted(REQUIRED_MATCH_COLUMNS)
    df_eval = df.select(needed_cols).collect()
    original_count = df_eval.height
    
    def get_hash(x):
        return hashlib.sha1(x.encode('utf-8')).hexdigest()[:16] if x else None
        
    df_eval = df_eval.with_columns([
        pl.concat_str([
            pl.col("brand_clean").fill_null(""),
            pl.col("product_core_name").fill_null(""),
            pl.col("category_l1").fill_null("")
        ], separator="|").alias("family_hash_input")
    ])
    
    df_eval = df_eval.with_columns([
        pl.col("family_hash_input").map_elements(get_hash, return_dtype=pl.Utf8).alias("product_family_id")
    ])
    
    out_matches = []
    reviews = []
    
    grouped = df_eval.partition_by("product_family_id", as_dict=True)
    
    for family_key, group_df in grouped.items():
        family_id = family_key[0] if isinstance(family_key, tuple) else family_key
        
        records = group_df.to_dicts()
        if len(records) == 1:
            r = records[0]
            out_matches.append({
                "record_id": r["record_id"],
                "product_family_id": family_id,
                "cross_market_product_id": get_hash(r["record_id"]),
                "match_status": "SINGLETON",
                "match_score": 100.0,
                "match_method": "NONE",
                "matched_platform_count": 1
            })
            continue
            
        clusters = []
        
        def _normalize_variant(v):
            return (v or "").strip().lower()

        def _normalize_size(val):
            if val is None:
                return None
            try:
                import math
                if math.isnan(val):
                    return None
            except (TypeError, ValueError):
                pass
            return val

        for r in records:
            assigned = False
            for cluster in clusters:
                center = cluster["center_record"]
                
                size_value_match = _normalize_size(r.get("size_value")) == _normalize_size(center.get("size_value"))
                unit_value_match = (r.get("size_unit") or "").strip().lower() == (center.get("size_unit") or "").strip().lower()
                pack_match_bool = (r.get("pack_count") == center.get("pack_count"))
                brand_match_bool = (r.get("brand_clean") or "").strip().lower() == (center.get("brand_clean") or "").strip().lower()
                
                size_match = size_value_match and unit_value_match
                pack_match = pack_match_bool
                
                v_name1 = r.get("variant_name_clean") or ""
                v_name2 = center.get("variant_name_clean") or ""
                
                variant_identical = _normalize_variant(v_name1) == _normalize_variant(v_name2)

                def get_keywords(name):
                    name_low = name.lower()
                    kw = set()
                    for k in ["shade", "fragrance", "refill", "bundle", "model", "set"]:
                        if k in name_low:
                            kw.add(k)
                    return kw
                
                kw1 = get_keywords(v_name1)
                kw2 = get_keywords(v_name2)
                keyword_conflict = kw1 != kw2
                
                sku_match = False
                if r.get("sku") and center.get("sku") and r.get("sku") == center.get("sku"):
                    sku_match = True
                    
                score = fuzz.token_sort_ratio(v_name1, v_name2)
                
                status = "UNMATCHED"
                reject_reason = ""
                
                if r.get("platform") == center.get("platform"):
                    reject_reason = "SAME_PLATFORM_ONLY"
                elif not brand_match_bool:
                    reject_reason = "BRAND_MISMATCH"
                elif not size_value_match:
                    reject_reason = "SIZE_MISMATCH"
                elif not unit_value_match:
                    reject_reason = "UNIT_MISMATCH"
                elif not pack_match_bool:
                    reject_reason = "PACK_MISMATCH"
                elif keyword_conflict:
                    reject_reason = "KEYWORD_CONFLICT"
                elif not variant_identical:
                    reject_reason = "VARIANT_MISMATCH"
                else:
                    if sku_match:
                        status = "EXACT"
                    elif score >= 95:
                        status = "EXACT"
                    elif score >= 85:
                        status = "HIGH_CONFIDENCE"
                    elif score >= 70:
                        status = "REVIEW_REQUIRED"
                    else:
                        reject_reason = "LOW_CONFIDENCE"
                
                if status in ["EXACT", "HIGH_CONFIDENCE", "REVIEW_REQUIRED"]:
                    cluster["members"].append(r)
                    out_matches.append({
                        "record_id": r["record_id"],
                        "product_family_id": family_id,
                        "cross_market_product_id": cluster["id"],
                        "match_status": status,
                        "match_score": float(score) if not sku_match else 100.0,
                        "match_method": "SKU" if sku_match else "RAPIDFUZZ",
                        "matched_platform_count": 0
                    })
                    assigned = True
                    
                    if status == "REVIEW_REQUIRED":
                        reviews.append({
                            "candidate_group_id": cluster["id"],
                            "candidate_method": "FAMILY_HASH",
                            "blocking_key": family_id,
                            "record_id_a": r["record_id"],
                            "platform_a": r.get("platform"),
                            "record_id_b": center["record_id"],
                            "platform_b": center.get("platform"),
                            "product_name_a": r.get("product_core_name"),
                            "product_name_b": center.get("product_core_name"),
                            "brand_a": r.get("brand_clean"),
                            "brand_b": center.get("brand_clean"),
                            "variant_a": r.get("variant_name_clean"),
                            "variant_b": center.get("variant_name_clean"),
                            "size_value_a": r.get("size_value"),
                            "size_unit_a": r.get("size_unit"),
                            "size_value_b": center.get("size_value"),
                            "size_unit_b": center.get("size_unit"),
                            "pack_count_a": r.get("pack_count"),
                            "pack_count_b": center.get("pack_count"),
                            "similarity_score": score,
                            "brand_match": brand_match_bool,
                            "size_match": size_value_match,
                            "unit_match": unit_value_match,
                            "pack_match": pack_match_bool,
                            "variant_match": variant_identical,
                            "identity_decision": "REVIEW_REQUIRED",
                            "rejection_reason": ""
                        })
                    break
                else:
                    reviews.append({
                        "candidate_group_id": cluster["id"],
                        "candidate_method": "FAMILY_HASH",
                        "blocking_key": family_id,
                        "record_id_a": r["record_id"],
                        "platform_a": r.get("platform"),
                        "record_id_b": center["record_id"],
                        "platform_b": center.get("platform"),
                        "product_name_a": r.get("product_core_name"),
                        "product_name_b": center.get("product_core_name"),
                        "brand_a": r.get("brand_clean"),
                        "brand_b": center.get("brand_clean"),
                        "variant_a": r.get("variant_name_clean"),
                        "variant_b": center.get("variant_name_clean"),
                        "size_value_a": r.get("size_value"),
                        "size_unit_a": r.get("size_unit"),
                        "size_value_b": center.get("size_value"),
                        "size_unit_b": center.get("size_unit"),
                        "pack_count_a": r.get("pack_count"),
                        "pack_count_b": center.get("pack_count"),
                        "similarity_score": score,
                        "brand_match": brand_match_bool,
                        "size_match": size_value_match,
                        "unit_match": unit_value_match,
                        "pack_match": pack_match_bool,
                        "variant_match": variant_identical,
                        "identity_decision": "REJECTED",
                        "rejection_reason": reject_reason
                    })
                        
            if not assigned:
                new_id = get_hash(r["record_id"])
                clusters.append({"center_record": r, "members": [r], "id": new_id})
                out_matches.append({
                    "record_id": r["record_id"],
                    "product_family_id": family_id,
                    "cross_market_product_id": new_id,
                    "match_status": "SINGLETON",
                    "match_score": 100.0,
                    "match_method": "EXACT",
                    "matched_platform_count": 0
                })
                
        for cluster in clusters:
            member_platforms = [m.get("platform") for m in cluster["members"]]
            platform_count = len(set(member_platforms))
            c_id = cluster["id"]
            
            for m in out_matches:
                if m["cross_market_product_id"] == c_id:
                    m["matched_platform_count"] = platform_count
                    if platform_count < 2:
                        if m["match_status"] != "UNMATCHED":
                            m["match_status"] = "SINGLETON"
                    else:
                        if m["match_status"] == "SINGLETON":
                            m["match_status"] = "EXACT"

    from src.config import config
    
    schema_dict = {
        "candidate_group_id": pl.Utf8,
        "candidate_method": pl.Utf8,
        "blocking_key": pl.Utf8,
        "record_id_a": pl.Utf8, "platform_a": pl.Utf8,
        "record_id_b": pl.Utf8, "platform_b": pl.Utf8,
        "product_name_a": pl.Utf8, "product_name_b": pl.Utf8,
        "brand_a": pl.Utf8, "brand_b": pl.Utf8,
        "variant_a": pl.Utf8, "variant_b": pl.Utf8,
        "size_value_a": pl.Float64, "size_unit_a": pl.Utf8,
        "size_value_b": pl.Float64, "size_unit_b": pl.Utf8,
        "pack_count_a": pl.Int64, "pack_count_b": pl.Int64,
        "similarity_score": pl.Float64,
        "brand_match": pl.Boolean,
        "size_match": pl.Boolean,
        "unit_match": pl.Boolean,
        "pack_match": pl.Boolean,
        "variant_match": pl.Boolean,
        "identity_decision": pl.Utf8,
        "rejection_reason": pl.Utf8
    }
    
    if run_id:
        out_path = config.runs_dir / run_id / "match_review.csv"
        out_path.parent.mkdir(parents=True, exist_ok=True)
    else:
        out_path = config.output_dir / "match_review.csv"
        
    if reviews:
        pl.DataFrame(reviews, schema=schema_dict).write_csv(out_path)
    else:
        pl.DataFrame(schema=schema_dict).write_csv(out_path)
        
    validate_match_rows(out_matches)

    MATCH_SCHEMA = {
        "record_id": pl.Utf8,
        "product_family_id": pl.Utf8,
        "cross_market_product_id": pl.Utf8,
        "match_status": pl.Utf8,
        "match_score": pl.Float64,
        "match_method": pl.Utf8,
        "matched_platform_count": pl.Int64
    }
    
    matches_df = pl.from_dicts(
        out_matches,
        schema=MATCH_SCHEMA,
        infer_schema_length=None,
        strict=True,
    )
    
    if matches_df["record_id"].null_count() > 0:
        raise ValueError("Matching output contains null record_id")
        
    if matches_df["record_id"].n_unique() != matches_df.height:
        duplicates = (
            matches_df
            .group_by("record_id")
            .len()
            .filter(pl.col("len") > 1)
        )
        raise ValueError(
            f"Matching output contains duplicate record_id: "
            f"{duplicates.head(20).to_dicts()}"
        )
        
    before_count = df.collect().height
    
    result = df.collect().join(
        matches_df,
        on="record_id",
        how="left",
        validate="1:1",
    )
    
    after_count = result.height
    if before_count != after_count:
        raise ValueError(
            f"Matching join changed row count: "
            f"before={before_count}, after={after_count}"
        )
        
    return result.lazy()
