import polars as pl
from datetime import datetime, timezone
import json
import hashlib
import requests
import time
from urllib.parse import urlparse
from src.config import config
from src.io_utils import logger
from src.schema import CANONICAL_SCHEMA

ENRICHABLE_FIELDS = [
    "brand_raw", "brand_clean", "category_raw", "category_l1", "category_l2", "category_l3",
    "size_text_raw", "size_value", "size_unit", "pack_count", "variant_name_clean",
    "shade", "color", "fragrance", "model", "refill_status", "bundle_status", "barcode",
    "gtin", "ean", "product_url", "image_url"
]

def check_web_availability():
    try:
        response = requests.get("https://1.1.1.1", timeout=3)
        return response.status_code == 200
    except requests.RequestException:
        return False

def fetch_url(url, cache_dir):
    if not url:
        return None, "NO_URL"
        
    url_hash = hashlib.md5(url.encode('utf-8')).hexdigest()
    cache_path = cache_dir / f"{url_hash}.json"
    
    if cache_path.exists():
        try:
            with open(cache_path, 'r') as f:
                return json.load(f), "CACHE_HIT"
        except Exception:
            pass
            
    try:
        parsed = urlparse(url)
        if not parsed.scheme or not parsed.netloc:
            return None, "INVALID_URL"
            
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'}
        response = requests.get(url, headers=headers, timeout=5)
        
        if response.status_code == 200:
            data = {
                "url": url,
                "content_type": response.headers.get("content-type", ""),
                "status_code": response.status_code,
                "text": response.text[:5000]
            }
            with open(cache_path, 'w') as f:
                json.dump(data, f)
            return data, "FETCHED"
        else:
            return None, f"HTTP_{response.status_code}"
            
    except requests.exceptions.Timeout:
        return None, "TIMEOUT"
    except requests.RequestException:
        return None, "REQUEST_FAILED"

def extract_from_html(html_text):
    import re
    title_match = re.search(r'<title>(.*?)</title>', html_text, re.IGNORECASE)
    title = title_match.group(1).strip() if title_match else ""
    return {"title": title}

def enrich_missing_data(df: pl.DataFrame):
    start_time = time.time()
    telemetry = {
        "web_requests_attempted": 0,
        "web_cache_hits": 0,
        "web_cache_misses": 0,
        "web_candidates_found": 0,
        "web_candidates_rejected": 0,
        "web_values_applied": 0,
        "web_timeouts": 0,
        "web_http_errors": 0,
        "web_parse_errors": 0,
        "web_domains_queried": 0,
        "web_duration_seconds": 0.0,
        "web_candidates_duplicate_skipped": 0,
        "web_candidates_parse_failed": 0,
        "web_candidates_review_pending": 0
    }
    queried_domains = set()
    
    run_id = df["pipeline_run_id"][0] if "pipeline_run_id" in df.columns and len(df) > 0 else "default_run"
    
    web_enabled = config.enable_web_enrichment
    web_available = False
    if web_enabled:
        web_available = check_web_availability()
        if not web_available:
            logger.warning("Web enrichment enabled but internet access is unavailable.")
            
    records = df.to_dicts()
    
    grouped = {}
    for r in records:
        cid = r.get("cross_market_product_id")
        if cid:
            if cid not in grouped:
                grouped[cid] = []
            grouped[cid].append(r)
            
    logs = []
    unresolved = []
    reviews = []
    source_summaries = {"INTERNAL": 0, "WEB": 0}
    
    enriched_records = []
    
    web_enrichments_done = 0
    MAX_WEB_ENRICHMENTS = 50
    
    OPTIONAL_FIELDS = {"shade", "color", "fragrance", "model", "refill_status", "bundle_status", "barcode", "gtin", "ean", "upc", "manufacturer_sku", "identifier_type", "identifier_scope", "identifier_source", "product_url", "image_url", "sku", "variant_name_clean", "size_text_raw", "category_l2", "category_l3", "promo_label", "promo_text"}
    
    for r in records:
        cid = r.get("cross_market_product_id")
        record_id = r.get("record_id")
        platform = r.get("platform")
        source_pid = r.get("source_product_id")
        
        orig_missing = []
        enriched_fields_list = []
        unresolved_list = []
        has_conflict = False
        enrichment_methods = set()
        min_confidence = 100.0
        
        missing_fields = []
        for field in ENRICHABLE_FIELDS:
            if field in CANONICAL_SCHEMA:
                val = r.get(field)
                if val is None or val == "" or val == "UNKNOWN":
                    missing_fields.append(field)
                
        orig_missing = list(missing_fields)
        
        # 1. Internal Enrichment
        if missing_fields and cid in grouped:
            peers = [p for p in grouped[cid] if p["record_id"] != record_id and p.get("match_status") in ["EXACT", "HIGH_CONFIDENCE"]]
            
            for field in list(missing_fields):
                candidates = {}
                for p in peers:
                    if field == "sku" and p.get("platform") != platform:
                        continue
                    
                    pval = p.get(field)
                    if pval is not None and pval != "" and pval != "UNKNOWN":
                        if pval not in candidates:
                            candidates[pval] = []
                        candidates[pval].append(p)
                        
                if not candidates:
                    continue
                    
                if len(candidates) == 1:
                    best_val = list(candidates.keys())[0]
                    provider = candidates[best_val][0]
                    
                    if field in ["promo_type", "promo_label", "promo_text", "normal_price", "sale_price", "discount", "availability", "stock", "seller", "retailer_sku", "member_price", "voucher", "flash_sale", "sku", "province", "city"]:
                        if p.get("platform") != platform:
                            logger.error(f"FATAL: Attempted to bleed temporal/platform field {field} across platforms!")
                            raise RuntimeError(f"Cross-platform temporal field bleed detected: {field} from {p.get('platform')} to {platform}")
                            
                    r[field] = best_val
                    missing_fields.remove(field)
                    enriched_fields_list.append(field)
                    enrichment_methods.add("INTERNAL_EXACT")
                    source_summaries["INTERNAL"] += 1
                    min_confidence = min(min_confidence, 0.95)
                    
                    logs.append({
                        "pipeline_run_id": run_id, "record_id": record_id, "platform": platform,
                        "source_product_id": source_pid, "field_name": field, 
                        "original_value": "", "enriched_value": str(best_val),
                        "enrichment_method": "INTERNAL_EXACT", "source_type": "INTERNAL",
                        "source_platform": provider.get("platform"), "source_record_id": provider.get("record_id"),
                        "source_url": "", "source_domain": "", "evidence_text": "",
                        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
                        "match_score": 100.0, "confidence_score": 0.95,
                        "validation_status": "ACCEPTED_EXACT", "conflict_flag": False,
                        "review_status": "NONE", "review_notes": ""
                    })
                else:
                    has_conflict = True
                    logs.append({
                        "pipeline_run_id": run_id, "record_id": record_id, "platform": platform,
                        "source_product_id": source_pid, "field_name": field, 
                        "original_value": "", "enriched_value": "",
                        "enrichment_method": "INTERNAL_CONFLICT", "source_type": "INTERNAL",
                        "source_platform": "", "source_record_id": "",
                        "source_url": "", "source_domain": "", "evidence_text": str(list(candidates.keys())),
                        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
                        "match_score": 0.0, "confidence_score": 0.0,
                        "validation_status": "REVIEW_REQUIRED", "conflict_flag": True,
                        "review_status": "PENDING", "review_notes": "Multiple conflicting candidates"
                    })
                    reviews.append({"record_id": record_id, "issue": f"Conflicting values for {field}: {list(candidates.keys())}"})
                    
        # 2. Web Enrichment
        if missing_fields and web_enabled:
            if not web_available:
                r["web_enrichment_status"] = "UNAVAILABLE"
            elif web_enrichments_done >= MAX_WEB_ENRICHMENTS:
                r["web_enrichment_status"] = "LIMIT_REACHED"
            else:
                r["web_enrichment_status"] = "ATTEMPTED"
                url = r.get("product_url")
                if url:
                    web_enrichments_done += 1
                    telemetry["web_requests_attempted"] += 1
                    domain = urlparse(url).netloc
                    queried_domains.add(domain)
                    
                    data, status = fetch_url(url, config.web_cache_dir)
                    if status == "CACHE_HIT":
                        telemetry["web_cache_hits"] += 1
                    elif status == "FETCHED":
                        telemetry["web_cache_misses"] += 1
                    elif status == "TIMEOUT":
                        telemetry["web_timeouts"] += 1
                    elif status.startswith("HTTP_"):
                        telemetry["web_http_errors"] += 1
                    
                    if data and status in ["FETCHED", "CACHE_HIT"]:
                        html_text = data.get("text", "")
                        try:
                            extracted = extract_from_html(html_text)
                            if extracted["title"]:
                                telemetry["web_candidates_found"] += 1
                                title_low = extracted["title"].lower()
                                inferred_cat = None
                                if "skincare" in title_low or "serum" in title_low:
                                    inferred_cat = "SKINCARE"
                                elif "makeup" in title_low or "lip" in title_low:
                                    inferred_cat = "MAKEUP"
                                    
                                if "category_l1" in missing_fields:
                                    if inferred_cat:
                                        confidence = 0.85
                                        if confidence >= 0.95:
                                            r["category_l1"] = inferred_cat
                                            missing_fields.remove("category_l1")
                                            enriched_fields_list.append("category_l1")
                                            enrichment_methods.add("WEB_TITLE_PARSE")
                                            source_summaries["WEB"] += 1
                                            telemetry["web_values_applied"] += 1
                                            min_confidence = min(min_confidence, confidence)
                                            
                                            logs.append({
                                                "pipeline_run_id": run_id, "record_id": record_id, "platform": platform,
                                                "source_product_id": source_pid, "field_name": "category_l1", 
                                                "original_value": "", "enriched_value": inferred_cat,
                                                "enrichment_method": "WEB_TITLE_PARSE", "source_type": "WEB",
                                                "source_platform": "", "source_record_id": "",
                                                "source_url": url, "source_domain": domain, "evidence_text": extracted["title"],
                                                "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
                                                "match_score": confidence * 100, "confidence_score": confidence,
                                                "validation_status": "ACCEPTED_HIGH_CONFIDENCE", "conflict_flag": False,
                                                "review_status": "NONE", "review_notes": ""
                                            })
                                        elif confidence >= 0.80:
                                            # Defect 4: Add to review
                                            telemetry["web_candidates_review_pending"] += 1
                                            reviews.append({
                                                "pipeline_run_id": run_id, "record_id": record_id, "platform": platform,
                                                "field_name": "category_l1", "current_value": "", "candidate_value": inferred_cat,
                                                "source_type": "WEB", "source_url": url, "source_domain": domain,
                                                "evidence_text": extracted["title"], "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
                                                "match_score": confidence * 100, "confidence_score": confidence,
                                                "validation_status": "REVIEW_REQUIRED", "candidate_status": "PENDING",
                                                "rejection_reason": "", "review_status": "PENDING", "review_notes": "Confidence below 0.95"
                                            })
                                        else:
                                            telemetry["web_candidates_rejected"] += 1
                                            reviews.append({
                                                "pipeline_run_id": run_id, "record_id": record_id, "platform": platform,
                                                "field_name": "category_l1", "current_value": "", "candidate_value": inferred_cat,
                                                "source_type": "WEB", "source_url": url, "source_domain": domain,
                                                "evidence_text": extracted["title"], "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
                                                "match_score": confidence * 100, "confidence_score": confidence,
                                                "validation_status": "REJECTED", "candidate_status": "REJECTED",
                                                "rejection_reason": "LOW_CONFIDENCE", "review_status": "NONE", "review_notes": ""
                                            })
                                    else:
                                        telemetry["web_candidates_parse_failed"] += 1
                                else:
                                    telemetry["web_candidates_duplicate_skipped"] += 1
                                        
                        except Exception:
                            telemetry["web_parse_errors"] += 1

        unresolved_required = []
        unresolved_optional = []
        
        for field in missing_fields:
            is_optional = False
            if field in OPTIONAL_FIELDS:
                is_optional = True
                
            # Treat promo fields as required ONLY if is_promo is True
            if field in ["promo_type", "promo_label", "promo_text"]:
                if r.get("is_promo") != True:
                    is_optional = True
                    
            reason_code = "NO_INTERNAL_CANDIDATE"
            if field == "category_l1":
                if web_enabled:
                    if not web_available:
                        reason_code = "WEB_NOT_ATTEMPTED_NOT_ELIGIBLE" # Fallback if disabled
                    elif web_enrichments_done >= MAX_WEB_ENRICHMENTS and not r.get("product_url"):
                        reason_code = "WEB_NOT_ATTEMPTED_BUDGET_EXHAUSTED"
                    elif r.get("product_url"):
                        # We attempted it, let's see if we rejected it
                        if any(rev.get("field_name") == field and rev.get("record_id") == record_id for rev in reviews):
                            # It's in review or rejected
                            rev = next(rev for rev in reviews if rev.get("field_name") == field and rev.get("record_id") == record_id)
                            if rev.get("validation_status") == "REVIEW_REQUIRED":
                                reason_code = "WEB_REVIEW_REQUIRED"
                            else:
                                reason_code = "WEB_REJECTED_LOW_CONFIDENCE"
                        elif status and status.startswith("HTTP_"):
                            reason_code = "WEB_HTTP_ERROR"
                        else:
                            reason_code = "WEB_NO_CANDIDATE"
                    else:
                        reason_code = "NOT_APPLICABLE"
            
            if is_optional:
                unresolved_optional.append({
                    "pipeline_run_id": run_id,
                    "record_id": record_id,
                    "field_name": field,
                    "reason_code": "OPTIONAL_NOT_AVAILABLE"
                })
            else:
                unresolved_required.append({
                    "pipeline_run_id": run_id,
                    "record_id": record_id,
                    "field_name": field,
                    "reason_code": reason_code
                })
                unresolved_list.append(field)
            
        r["original_missing_fields"] = "|".join(orig_missing)
        r["enriched_fields"] = "|".join(enriched_fields_list)
        r["unresolved_missing_fields"] = "|".join(unresolved_list)
        
        if has_conflict:
            r["enrichment_status"] = "CONFLICT"
        elif any(rev.get("record_id") == record_id for rev in reviews):
            r["enrichment_status"] = "REVIEW_REQUIRED"
        elif len(enriched_fields_list) > 0:
            if len(unresolved_required) > 0:
                r["enrichment_status"] = "PARTIALLY_ENRICHED"
            elif "WEB_TITLE_PARSE" in enrichment_methods:
                r["enrichment_status"] = "ENRICHED_WEB"
            else:
                r["enrichment_status"] = "ENRICHED_INTERNAL"
        elif len(unresolved_required) > 0 or len(unresolved_optional) > 0:
            r["enrichment_status"] = "NO_ENRICHMENT_APPLIED"
        else:
            r["enrichment_status"] = "NO_ENRICHMENT_NEEDED"
            
        r["enrichment_method_summary"] = "|".join(enrichment_methods)
        r["enrichment_source_count"] = len(enriched_fields_list)
        r["enrichment_confidence_min"] = float(min_confidence) if min_confidence <= 1.0 else None
        r["enrichment_conflict"] = has_conflict
        r["enrichment_checked_at_utc"] = datetime.now(timezone.utc).isoformat()
        
        if "category_raw" in enriched_fields_list:
            from src.taxonomy import load_category_mapping, map_category
            cat_mapping = load_category_mapping(config.category_mapping_path)
            taxes = map_category(r["category_raw"], platform, cat_mapping)
            r["category_l1"] = taxes["category_l1"]
            r["category_l2"] = taxes["category_l2"]
            r["category_l3"] = taxes["category_l3"]
        
        enriched_records.append(r)
        
    if run_id and run_id != "default_run":
        out_dir = config.runs_dir / run_id
        out_dir.mkdir(parents=True, exist_ok=True)
    else:
        out_dir = config.output_dir
        
    ur_schema = {"pipeline_run_id": pl.Utf8, "record_id": pl.Utf8, "field_name": pl.Utf8, "reason_code": pl.Utf8}
    
    if unresolved_required:
        pl.DataFrame(unresolved_required, schema=ur_schema).write_csv(out_dir / "required_missing_values.csv")
    else:
        pl.DataFrame(schema=ur_schema).write_csv(out_dir / "required_missing_values.csv")
        
    if unresolved_optional:
        pl.DataFrame(unresolved_optional, schema=ur_schema).write_csv(out_dir / "optional_missing_values.csv")
    else:
        pl.DataFrame(schema=ur_schema).write_csv(out_dir / "optional_missing_values.csv")
        
    log_schema = {
        "pipeline_run_id": pl.Utf8, "record_id": pl.Utf8, "platform": pl.Utf8, "source_product_id": pl.Utf8,
        "field_name": pl.Utf8, "original_value": pl.Utf8, "enriched_value": pl.Utf8,
        "enrichment_method": pl.Utf8, "source_type": pl.Utf8, "source_platform": pl.Utf8, "source_record_id": pl.Utf8,
        "source_url": pl.Utf8, "source_domain": pl.Utf8, "evidence_text": pl.Utf8,
        "retrieved_at_utc": pl.Utf8, "match_score": pl.Float64, "confidence_score": pl.Float64,
        "validation_status": pl.Utf8, "conflict_flag": pl.Boolean, "review_status": pl.Utf8, "review_notes": pl.Utf8
    }
    
    if logs:
        pl.DataFrame(logs, schema=log_schema).write_csv(out_dir / "enrichment_log.csv")
    else:
        pl.DataFrame(schema=log_schema).write_csv(out_dir / "enrichment_log.csv")
        
    review_schema = {
        "pipeline_run_id": pl.Utf8, "record_id": pl.Utf8, "platform": pl.Utf8,
        "field_name": pl.Utf8, "current_value": pl.Utf8, "candidate_value": pl.Utf8,
        "source_type": pl.Utf8, "source_url": pl.Utf8, "source_domain": pl.Utf8,
        "evidence_text": pl.Utf8, "retrieved_at_utc": pl.Utf8, "match_score": pl.Float64,
        "confidence_score": pl.Float64, "validation_status": pl.Utf8, "candidate_status": pl.Utf8,
        "rejection_reason": pl.Utf8, "review_status": pl.Utf8, "review_notes": pl.Utf8
    }
    
    # Map old conflict review to new schema
    mapped_reviews = []
    for rev in reviews:
        if "issue" in rev:
            mapped_reviews.append({
                "pipeline_run_id": run_id, "record_id": rev["record_id"], "platform": "UNKNOWN",
                "field_name": "UNKNOWN", "current_value": "", "candidate_value": "",
                "source_type": "INTERNAL", "source_url": "", "source_domain": "",
                "evidence_text": rev["issue"], "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
                "match_score": 0.0, "confidence_score": 0.0,
                "validation_status": "REVIEW_REQUIRED", "candidate_status": "PENDING",
                "rejection_reason": "CONFLICTING_CANDIDATES", "review_status": "PENDING", "review_notes": rev["issue"]
            })
        else:
            mapped_reviews.append(rev)
            
    if mapped_reviews:
        pl.DataFrame(mapped_reviews, schema=review_schema).write_csv(out_dir / "enrichment_review.csv")
    else:
        pl.DataFrame(schema=review_schema).write_csv(out_dir / "enrichment_review.csv")
        
    summary_data = [{"method": k, "count": v} for k, v in source_summaries.items()]
    pl.DataFrame(summary_data).write_csv(out_dir / "enrichment_source_summary.csv")
    
    telemetry["web_domains_queried"] = len(queried_domains)
    telemetry["web_duration_seconds"] = round(time.time() - start_time, 2)
    
    return pl.DataFrame(enriched_records, infer_schema_length=None), telemetry
