import polars as pl
import re

def load_category_mapping(path):
    try:
        df = pl.read_csv(path)
        if len(df) == 0:
            return []
        return df.to_dicts()
    except Exception:
        return []

def generate_category_proposals(df: pl.DataFrame, run_id: str = None):
    """Generate category mapping proposals in the required review format."""
    from src.config import config
    
    if "category_l1" not in df.columns or "category_raw" not in df.columns:
        return
        
    cats = df.filter(pl.col("category_raw").is_not_null()).group_by([
        "category_raw", "category_l1", "category_l2", "category_l3", 
        "category_mapping_confidence", "category_mapping_rule"
    ]).agg([
        pl.col("platform").unique().alias("platforms"),
        pl.len().alias("affected_record_count"),
        pl.col("product_name_raw").head(3).alias("examples")
    ]).sort("affected_record_count", descending=True)
    
    proposals = []
    for row in cats.iter_rows(named=True):
        c = row["category_raw"]
        if not c:
            continue
            
        c_lower = c.lower()
        conf = row["category_mapping_confidence"]
        rule = row["category_mapping_rule"]
        l1 = row["category_l1"]
        l2 = row["category_l2"] or "UNKNOWN"
        l3 = row["category_l3"] or "UNKNOWN"
        
        status = "REVIEW_REQUIRED"
        if conf == "MAPPED":
            status = "APPLIED_APPROVED_MAPPING"
        elif conf == "AUTO_APPROVED_EXACT":
            status = "AUTO_APPROVED_EXACT"
        elif conf == "HEURISTIC":
            status = "PROPOSED"
        elif rule == "INVALID_PATTERN":
            status = "REJECTED"
            
        score = 0.0
        if status in ["APPLIED_APPROVED_MAPPING", "AUTO_APPROVED_EXACT"]:
            score = 1.0
        elif status == "PROPOSED":
            score = 0.5
            
        proposals.append({
            "raw_pattern": c,
            "source_platforms": "|".join(row["platforms"]),
            "affected_record_count": row["affected_record_count"],
            "example_products": " || ".join([str(x) for x in row["examples"] if x]),
            "proposed_category_l1": l1,
            "proposed_category_l2": l2,
            "proposed_category_l3": l3,
            "mapping_method": conf,
            "evidence": str(rule) if rule else ("Keyword match" if conf == "HEURISTIC" else ""),
            "confidence_score": score,
            "status": status,
            "review_notes": ""
        })
        
    schema_dict = {
        "raw_pattern": pl.Utf8, "source_platforms": pl.Utf8, "affected_record_count": pl.Int64,
        "example_products": pl.Utf8, "proposed_category_l1": pl.Utf8, "proposed_category_l2": pl.Utf8,
        "proposed_category_l3": pl.Utf8, "mapping_method": pl.Utf8, "evidence": pl.Utf8,
        "confidence_score": pl.Float64, "status": pl.Utf8, "review_notes": pl.Utf8
    }
    
    if run_id:
        out_dir = config.runs_dir / run_id
        out_dir.mkdir(parents=True, exist_ok=True)
    else:
        out_dir = config.output_dir
        
    if proposals:
        prop_df = pl.DataFrame(proposals, schema=schema_dict)
        prop_df = prop_df.sort(["raw_pattern", "source_platforms", "proposed_category_l1", "proposed_category_l2", "proposed_category_l3", "affected_record_count"])
        prop_df.filter(pl.col("status").is_in(["REVIEW_REQUIRED", "REJECTED"])).write_csv(out_dir / "unmapped_category_patterns.csv")
        prop_df.write_csv(out_dir / "category_mapping_review.csv")
    else:
        pl.DataFrame(schema=schema_dict).write_csv(out_dir / "unmapped_category_patterns.csv")
        pl.DataFrame(schema=schema_dict).write_csv(out_dir / "category_mapping_review.csv")
        
    # missing_category_source_records.csv
    missing_cat_df = df.filter(pl.col("category_l1") == "UNKNOWN").select([
        "pipeline_run_id", "record_id", "platform", "product_name_raw", "category_raw"
    ]) if "pipeline_run_id" in df.columns else df.filter(pl.col("category_l1") == "UNKNOWN").select([
        "record_id", "platform", "product_name_raw", "category_raw"
    ])
    missing_cat_df.write_csv(out_dir / "missing_category_source_records.csv")

def map_category(raw_category: str, platform: str, mapping_rules: list, product_name: str = "") -> dict:
    result = {
        "category_l1": "UNKNOWN",
        "category_l2": None,
        "category_l3": None,
        "category_mapping_confidence": "UNMAPPED",
        "category_mapping_rule": None
    }
    
    if not raw_category or not isinstance(raw_category, str):
        return result
        
    cat_lower = raw_category.lower()
    name_lower = (product_name or "").lower()
    
    result["title_category_conflict_flag"] = False
    result["title_detected_product_type"] = None
    result["conflict_resolution"] = None
    result["source_category_interpretation"] = None
    
    invalid_patterns = [r"cs@", r"customer service", r"hubungi kami", r"contact us", r"@", r"email addresses", r"navigation text", r"footer text"]
    if any(re.search(p, cat_lower) for p in invalid_patterns):
        result["category_mapping_rule"] = "INVALID_PATTERN"
        return result
        
    sorted_rules = sorted([r for r in mapping_rules if r.get("active", "true").lower() == "true"], 
                          key=lambda x: int(x.get("priority", 999)))
                          
    for rule in sorted_rules:
        rule_plat = str(rule.get("platform", "")).upper()
        if rule_plat and rule_plat != "ALL" and rule_plat != platform.upper():
            continue
            
        pattern = rule.get("raw_pattern", "")
        if not pattern:
            continue
            
        if re.search(pattern, cat_lower, flags=re.IGNORECASE):
            result["category_l1"] = rule.get("category_l1", "UNKNOWN")
            result["category_l2"] = rule.get("category_l2")
            result["category_l3"] = rule.get("category_l3")
            result["category_mapping_confidence"] = "MAPPED"
            result["category_mapping_rule"] = pattern
            result["source_category_interpretation"] = result["category_l1"]
            break
            
    # Deterministic Title Overrides (Defect 9)
    exact_mapping = {
        "hair mask": ("HAIRCARE", "HAIR_TREATMENT", "HAIR_MASK"),
        "dry shampoo": ("HAIRCARE", "SHAMPOO", "DRY_SHAMPOO"),
        "shampoo": ("HAIRCARE", "SHAMPOO", None),
        "sheet mask": ("SKINCARE", "FACE_MASK", "SHEET_MASK"),
        "face wash": ("SKINCARE", "CLEANSER", "FACE_WASH"),
        "eye cream": ("SKINCARE", "EYE_CARE", "EYE_CREAM"),
        "sunscreen": ("SKINCARE", "SUN_CARE", "SUNSCREEN"),
        "conditioner": ("HAIRCARE", "CONDITIONER", None)
    }
    
    for k, v in exact_mapping.items():
        # Check if the title clearly indicates this product type
        if k in name_lower:
            result["title_detected_product_type"] = v[0]
            if result["category_l1"] != "UNKNOWN" and result["category_l1"] != v[0]:
                result["title_category_conflict_flag"] = True
                result["conflict_resolution"] = f"OVERRIDE_TO_{v[0]}"
                result["category_l1"] = v[0]
                result["category_l2"] = v[1]
                result["category_l3"] = v[2]
                result["category_mapping_confidence"] = "DETERMINISTIC_TITLE_OVERRIDE"
                result["category_mapping_rule"] = f"Title contains '{k}'"
            elif result["category_l1"] == "UNKNOWN":
                result["category_l1"] = v[0]
                result["category_l2"] = v[1]
                result["category_l3"] = v[2]
                result["category_mapping_confidence"] = "AUTO_APPROVED_EXACT"
                result["category_mapping_rule"] = f"Title contains '{k}'"
            break
    if result["category_l1"] == "UNKNOWN":
        matched_exact = False
        for k, v in exact_mapping.items():
            if k in cat_lower:
                result["category_l1"] = v[0]
                result["category_l2"] = v[1]
                result["category_l3"] = v[2]
                result["category_mapping_confidence"] = "AUTO_APPROVED_EXACT"
                result["category_mapping_rule"] = f"Category contains '{k}'"
                matched_exact = True
                break
                
        if not matched_exact:
            combined_text = cat_lower + " " + name_lower
            if any(w in combined_text for w in ["skin", "serum", "moisturizer", "cleanser", "toner"]):
                result["category_l1"] = "SKINCARE"
                result["category_mapping_confidence"] = "HEURISTIC"
            elif any(w in combined_text for w in ["makeup", "lip", "foundation", "mascara", "blush", "eyeshadow"]):
                result["category_l1"] = "MAKEUP"
                result["category_mapping_confidence"] = "HEURISTIC"
            elif any(w in combined_text for w in ["hair"]):
                result["category_l1"] = "HAIRCARE"
                result["category_mapping_confidence"] = "HEURISTIC"
            elif any(w in combined_text for w in ["body", "bath", "shower", "lotion", "deodorant"]):
                result["category_l1"] = "BODY_CARE"
                result["category_mapping_confidence"] = "HEURISTIC"
            elif any(w in combined_text for w in ["fragrance", "parfum", "cologne", "perfume", "edt", "edp"]):
                result["category_l1"] = "FRAGRANCE"
                result["category_mapping_confidence"] = "HEURISTIC"
            
    return result
