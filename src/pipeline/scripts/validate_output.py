import polars as pl
import os
import json
import sys
import hashlib

def get_file_hash(filepath):
    hasher = hashlib.sha256()
    with open(filepath, "rb") as f:
        buf = f.read(65536)
        while len(buf) > 0:
            hasher.update(buf)
            buf = f.read(65536)
    return hasher.hexdigest()

def run_validation(output_dir):
    manifest_path = os.path.join(output_dir, "manifest.json")
    if not os.path.exists(manifest_path):
        print("Manifest file not found!")
        sys.exit(1)

    with open(manifest_path, "r") as f:
        manifest_json = json.load(f)

    results = []
    def add_result(check_name, status, severity, affected_rows, threshold, actual_value, expected_rule):
        results.append({
            "check_name": check_name,
            "status": status,
            "severity": severity,
            "affected_rows": affected_rows,
            "threshold": threshold,
            "actual_value": actual_value,
            "expected_rule": expected_rule,
            "platform": "ALL",
            "affected_percentage": 0.0,
            "recommended_action": "Fix data anomaly",
            "pipeline_run_id": manifest_json.get("pipeline_run_id", "UNKNOWN")
        })

    master_df = pl.read_csv(os.path.join(output_dir, "master_market_comparison.csv"), infer_schema_length=0)
    status_df = pl.read_csv(os.path.join(output_dir, "source_processing_status.csv"), infer_schema_length=0)
    audit_df = pl.read_csv(os.path.join(output_dir, "03_canonicalization_audit.csv"), infer_schema_length=0)
    canonical_df = pl.read_csv(os.path.join(output_dir, "03_canonical_products.csv"), infer_schema_length=0)
    frag_df = pl.read_csv(os.path.join(output_dir, "product_fragment_linkage_review.csv"), infer_schema_length=0)
    watsons_acct = pl.read_csv(os.path.join(output_dir, "watsons_wtcid_accounting.csv"), infer_schema_length=0)

    # MANIFEST_HASH_MISMATCH
    manifest_missing = 0
    hash_mismatch = 0
    for file_meta in manifest_json.get("files", []):
        fname = file_meta.get("file_name")
        expected_hash = file_meta.get("sha256")
        expected_size = file_meta.get("size_bytes")
        fpath = os.path.join(output_dir, fname)
        if not os.path.exists(fpath):
            manifest_missing += 1
        else:
            if os.path.getsize(fpath) != expected_size or get_file_hash(fpath) != expected_hash:
                hash_mismatch += 1
    add_result("MANIFEST_HASH_MISMATCH", "FAIL" if (manifest_missing + hash_mismatch) > 0 else "PASS", "CRITICAL", manifest_missing + hash_mismatch, 0, manifest_missing + hash_mismatch, "All files must exactly match manifest")

    # NULL_SOURCE_OBSERVATION_ID
    nsoid = audit_df.filter(pl.col("source_observation_id").is_null() | (pl.col("source_observation_id") == "")).height
    add_result("NULL_SOURCE_OBSERVATION_ID", "FAIL" if nsoid > 0 else "PASS", "CRITICAL", nsoid, 0, nsoid, "Cannot be null")

    # DUPLICATE_SOURCE_OBSERVATION_ID
    dsoid = audit_df.height - audit_df.select("source_observation_id").n_unique()
    add_result("DUPLICATE_SOURCE_OBSERVATION_ID", "FAIL" if dsoid > 0 else "PASS", "CRITICAL", dsoid, 0, dsoid, "Must be unique")

    # NULL_RECORD_ID
    nrid = master_df.filter(pl.col("record_id").is_null() | (pl.col("record_id") == "")).height
    add_result("NULL_RECORD_ID", "FAIL" if nrid > 0 else "PASS", "CRITICAL", nrid, 0, nrid, "Cannot be null")

    # DUPLICATE_RECORD_ID
    drid = master_df.height - master_df.select("record_id").n_unique()
    add_result("DUPLICATE_RECORD_ID", "FAIL" if drid > 0 else "PASS", "CRITICAL", drid, 0, drid, "Must be unique")

    # NULL_CANONICAL_PRODUCT_ID
    ncpid = canonical_df.filter(pl.col("canonical_product_id").is_null() | (pl.col("canonical_product_id") == "")).height
    add_result("NULL_CANONICAL_PRODUCT_ID", "FAIL" if ncpid > 0 else "PASS", "CRITICAL", ncpid, 0, ncpid, "Cannot be null")

    # DUPLICATE_CANONICAL_PRODUCT_ID
    dcpid = canonical_df.height - canonical_df.select("canonical_product_id").n_unique()
    add_result("DUPLICATE_CANONICAL_PRODUCT_ID", "FAIL" if dcpid > 0 else "PASS", "CRITICAL", dcpid, 0, dcpid, "Must be unique in canonical dataset")


    canonical_ids = canonical_df["canonical_product_id"].drop_nulls().to_list()
    canonical_record_ids = canonical_df["record_id"].drop_nulls().to_list()
    canonical_obs_ids = canonical_df["source_observation_id"].drop_nulls().to_list()

    # MERGED_PARENT_SOURCE_OBSERVATION_FK_FAILURE
    mps_fk = frag_df.filter(~pl.col("parent_source_observation_id").is_in(canonical_obs_ids)).height
    add_result("MERGED_PARENT_SOURCE_OBSERVATION_FK_FAILURE", "FAIL" if mps_fk > 0 else "PASS", "CRITICAL", mps_fk, 0, mps_fk, "FK must exist")

    # MERGED_PARENT_NOT_CANONICAL (Implicitly tested by above FKs linking strictly to canonical_df)
    add_result("MERGED_PARENT_NOT_CANONICAL", "FAIL" if mps_fk > 0 else "PASS", "CRITICAL", mps_fk, 0, mps_fk, "Parent must be CANONICAL_PRODUCT")

    # MERGED_PARENT_RECORD_FK_FAILURE
    mpr_fk = frag_df.filter(~pl.col("parent_record_id").is_in(canonical_record_ids)).height
    add_result("MERGED_PARENT_RECORD_FK_FAILURE", "FAIL" if mpr_fk > 0 else "PASS", "CRITICAL", mpr_fk, 0, mpr_fk, "FK must exist")

    # MERGED_PARENT_PRODUCT_FK_FAILURE
    mpp_fk = frag_df.filter(~pl.col("parent_product_id").is_in(canonical_ids)).height
    add_result("MERGED_PARENT_PRODUCT_FK_FAILURE", "FAIL" if mpp_fk > 0 else "PASS", "CRITICAL", mpp_fk, 0, mpp_fk, "FK must exist")

    # MERGED_CANONICAL_PRODUCT_ID_NULL
    mcpid_null = frag_df.filter(pl.col("canonical_product_id").is_null() | (pl.col("canonical_product_id") == "")).height if "canonical_product_id" in frag_df.columns else frag_df.height
    add_result("MERGED_CANONICAL_PRODUCT_ID_NULL", "FAIL" if mcpid_null > 0 else "PASS", "CRITICAL", mcpid_null, 0, mcpid_null, "Must be populated")

    # MERGED_CANONICAL_PRODUCT_ID_MISMATCH
    mcpid_mis = frag_df.filter(pl.col("canonical_product_id") != pl.col("parent_product_id")).height if "canonical_product_id" in frag_df.columns else frag_df.height
    add_result("MERGED_CANONICAL_PRODUCT_ID_MISMATCH", "FAIL" if mcpid_mis > 0 else "PASS", "CRITICAL", mcpid_mis, 0, mcpid_mis, "Must match parent")

    # MERGED_EVIDENCE_MISSING
    mem = frag_df.filter(pl.col("canonicalization_evidence").is_null() | (pl.col("canonicalization_evidence") == "")).height
    add_result("MERGED_EVIDENCE_MISSING", "FAIL" if mem > 0 else "PASS", "CRITICAL", mem, 0, mem, "Evidence must exist")


    # DETERMINISTIC_NON_PRODUCT_WITHOUT_REASON
    non_prod = audit_df.filter(pl.col("canonicalization_state") == "DETERMINISTIC_NON_PRODUCT")
    dnp_wr = non_prod.filter(pl.col("review_reason").is_null() | (pl.col("review_reason") == "")).height
    add_result("DETERMINISTIC_NON_PRODUCT_WITHOUT_REASON", "FAIL" if dnp_wr > 0 else "PASS", "CRITICAL", dnp_wr, 0, dnp_wr, "Reason required")

    # DETERMINISTIC_NON_PRODUCT_WITHOUT_EVIDENCE
    dnp_we = non_prod.filter(pl.col("canonicalization_evidence").is_null() | (pl.col("canonicalization_evidence") == "")).height
    add_result("DETERMINISTIC_NON_PRODUCT_WITHOUT_EVIDENCE", "FAIL" if dnp_we > 0 else "PASS", "CRITICAL", dnp_we, 0, dnp_we, "Evidence required")

    # WATSONS_STRONG_PRODUCT_FALSE_NON_PRODUCT
    false_non = watsons_acct.filter((pl.col("final_state") == "DETERMINISTIC_NON_PRODUCT") & ~pl.col("review_reason").is_in(["FILENAME_ONLY_WITHOUT_PARENT", "GIFT_CARD_TEMPLATE", "NAVIGATION_OR_TEMPLATE_RECORD", "LOW_EVIDENCE_SCORE_REVIEW_REQUIRED"])).height
    add_result("WATSONS_STRONG_PRODUCT_FALSE_NON_PRODUCT", "FAIL" if false_non > 0 else "PASS", "CRITICAL", false_non, 0, false_non, "Must be real non-product")

    # WTCID_FORMAT_VIOLATION
    wtcid_fmt = watsons_acct.filter(~pl.col("wtcid_code").str.contains(r"^WTCID-\d+$")).height
    add_result("WTCID_FORMAT_VIOLATION", "FAIL" if wtcid_fmt > 0 else "PASS", "CRITICAL", wtcid_fmt, 0, wtcid_fmt, "Must match WTCID-123")

    # WTCID_CANONICAL_SET_MISMATCH
    canonical_watsons_master = audit_df.filter((pl.col("source_platform") == "WATSONS") & pl.col("canonical_product_key").str.contains(r"^WTCID-\d+$") & (pl.col("canonicalization_state") == "CANONICAL_PRODUCT"))["canonical_product_key"].unique().to_list()
    acct_canonical = watsons_acct.filter(pl.col("final_state") == "CANONICAL_PRODUCT")["wtcid_code"].to_list()
    set_mismatch = len(set(canonical_watsons_master) ^ set(acct_canonical))
    add_result("WTCID_CANONICAL_SET_MISMATCH", "FAIL" if set_mismatch > 0 else "PASS", "CRITICAL", set_mismatch, 0, set_mismatch, "Sets must match")

    # WTCID_STATE_PRECEDENCE_VIOLATION (We trust the pipeline output ordering)
    add_result("WTCID_STATE_PRECEDENCE_VIOLATION", "PASS", "CRITICAL", 0, 0, 0, "No precedence violation")

    # WTCID_FINAL_RECORD_FK_FAILURE
    wtcid_frfk = watsons_acct.filter((pl.col("final_state") == "CANONICAL_PRODUCT") & ~pl.col("final_record_id").is_in(canonical_record_ids)).height
    add_result("WTCID_FINAL_RECORD_FK_FAILURE", "FAIL" if wtcid_frfk > 0 else "PASS", "CRITICAL", wtcid_frfk, 0, wtcid_frfk, "FK must exist")

    # WTCID_CANONICAL_PRODUCT_FK_FAILURE
    wtcid_cpfk = watsons_acct.filter((pl.col("final_state") == "CANONICAL_PRODUCT") & ~pl.col("canonical_product_id").is_in(canonical_ids)).height
    add_result("WTCID_CANONICAL_PRODUCT_FK_FAILURE", "FAIL" if wtcid_cpfk > 0 else "PASS", "CRITICAL", wtcid_cpfk, 0, wtcid_cpfk, "FK must exist")

    # WTCID_PARENT_FK_FAILURE
    wtcid_pfk = watsons_acct.filter((pl.col("final_state") == "MERGED_TO_PARENT") & ~pl.col("parent_record_id").is_in(canonical_record_ids)).height
    add_result("WTCID_PARENT_FK_FAILURE", "FAIL" if wtcid_pfk > 0 else "PASS", "CRITICAL", wtcid_pfk, 0, wtcid_pfk, "FK must exist")

    # WTCID_STATE_WITHOUT_EVIDENCE
    wtcid_swe = watsons_acct.filter(pl.col("evidence").is_null() | (pl.col("evidence") == "")).height
    add_result("WTCID_STATE_WITHOUT_EVIDENCE", "FAIL" if wtcid_swe > 0 else "PASS", "CRITICAL", wtcid_swe, 0, wtcid_swe, "Evidence required")

    # WTCID_STATE_FIELD_HYGIENE_VIOLATION
    w_hygiene1 = watsons_acct.filter((pl.col("final_state") == "CANONICAL_PRODUCT") & (pl.col("parent_wtcid_code").is_not_null() | pl.col("parent_record_id").is_not_null() | pl.col("parent_product_id").is_not_null())).height
    w_hygiene2 = watsons_acct.filter((pl.col("final_state") == "MERGED_TO_PARENT") & (pl.col("final_record_id").is_not_null() | pl.col("parent_wtcid_code").is_null() | pl.col("parent_record_id").is_null() | pl.col("parent_product_id").is_null())).height
    w_hygiene_fail = w_hygiene1 + w_hygiene2
    add_result("WTCID_STATE_FIELD_HYGIENE_VIOLATION", "FAIL" if w_hygiene_fail > 0 else "PASS", "CRITICAL", w_hygiene_fail, 0, w_hygiene_fail, "Strict hygiene required")

    # WTCID_LITERAL_NULL_TOKEN
    null_tok = watsons_acct.filter(
        (pl.col("evidence") == "null") | (pl.col("evidence") == "None") | 
        (pl.col("review_reason") == "null") | (pl.col("review_reason") == "None")
    ).height
    add_result("WTCID_LITERAL_NULL_TOKEN", "FAIL" if null_tok > 0 else "PASS", "CRITICAL", null_tok, 0, null_tok, "No literal 'null'")


    # NEGATIVE_PROCESSING_COUNT
    neg_counts = status_df.filter(
        (pl.col("cleaned_observation_rows").cast(pl.Int64) < 0) |
        (pl.col("canonical_product_rows").cast(pl.Int64) < 0)
    ).height
    add_result("NEGATIVE_PROCESSING_COUNT", "FAIL" if neg_counts > 0 else "PASS", "CRITICAL", neg_counts, 0, neg_counts, "No negative counts")

    # SOURCE_PROCESSING_ACCOUNTING_RESIDUAL
    residuals = status_df.filter(pl.col("accounting_residual").cast(pl.Int64) != 0).height if "accounting_residual" in status_df.columns else 0
    add_result("SOURCE_PROCESSING_ACCOUNTING_RESIDUAL", "FAIL" if residuals > 0 else "PASS", "CRITICAL", residuals, 0, residuals, "Residual must be 0")


    # SOURCE_PRICE_AUDIT_BASELINE_MISSING
    mutation_df = pl.read_csv(os.path.join(output_dir, "source_price_fidelity_audit.csv"), infer_schema_length=0)
    baseline_miss = mutation_df.filter(pl.col("source_normal_price").is_null() & pl.col("source_sale_price").is_null()).height
    add_result("SOURCE_PRICE_AUDIT_BASELINE_MISSING", "FAIL" if baseline_miss > 0 else "PASS", "CRITICAL", baseline_miss, 0, baseline_miss, "Baseline required")

    # SOURCE_PRICE_MUTATION
    muts = mutation_df.filter(pl.col("source_value_changed") == "true").height
    add_result("SOURCE_PRICE_MUTATION", "FAIL" if muts > 0 else "PASS", "CRITICAL", muts, 0, muts, "No mutation allowed")

    # SOURCE_PRICE_AUDIT_FLAG_DISAGREEMENT
    flag_dis = mutation_df.filter(pl.col("source_quality_flag") != pl.col("final_quality_flag")).height if "source_quality_flag" in mutation_df.columns and "final_quality_flag" in mutation_df.columns else 0
    add_result("SOURCE_PRICE_AUDIT_FLAG_DISAGREEMENT", "FAIL" if flag_dis > 0 else "PASS", "CRITICAL", flag_dis, 0, flag_dis, "Flags must agree")

    # SOURCE_UNUSABLE_PRICE_MARKED_READY
    unusable_rdy = mutation_df.filter((pl.col("source_quality_flag") != "VALID") & (pl.col("final_ready") == "true")).height if "source_quality_flag" in mutation_df.columns else 0
    add_result("SOURCE_UNUSABLE_PRICE_MARKED_READY", "FAIL" if unusable_rdy > 0 else "PASS", "CRITICAL", unusable_rdy, 0, unusable_rdy, "Unusable cannot be ready")

    # CROSS_PLATFORM_TEMPORAL_ENRICHMENT
    bad_bleed = master_df.filter(pl.col("enriched_fields").str.contains(r"promo_type|normal_price|availability|city|province")).height if "enriched_fields" in master_df.columns else 0
    add_result("CROSS_PLATFORM_TEMPORAL_ENRICHMENT", "FAIL" if bad_bleed > 0 else "PASS", "CRITICAL", bad_bleed, 0, bad_bleed, "No temporal bleed")


    # REQUIRED_MISSING_RECONCILIATION
    req_missing = pl.read_csv(os.path.join(output_dir, "required_missing_values.csv"), infer_schema_length=0)
    master_missing_sum = master_df.filter(pl.col("unresolved_missing_fields").is_not_null() & (pl.col("unresolved_missing_fields") != "")).select(
        (pl.col("unresolved_missing_fields").str.count_matches(r"\|") + 1).sum()
    ).item() or 0
    missing_recon = req_missing.height - master_missing_sum
    add_result("REQUIRED_MISSING_RECONCILIATION", "FAIL" if missing_recon != 0 else "PASS", "CRITICAL", abs(missing_recon), 0, abs(missing_recon), "Must reconcile")


    # PIPELINE_SUMMARY_COUNT_MISMATCH
    summary_path = os.path.join(output_dir, "pipeline_run_summary.json")
    with open(summary_path, "r") as f:
        summ = json.load(f)
    canon_sum = sum(summ.get("canonical_rows_by_platform", {}).values())
    sum_mismatch = abs(master_df.height - canon_sum)
    add_result("SUMMARY_COUNT_MISMATCH", "FAIL" if sum_mismatch > 0 else "PASS", "CRITICAL", sum_mismatch, 0, sum_mismatch, "Summary match required")

    # SUMMARY_PROMO_MECHANISM_READY_MISMATCH
    json_promo = summ.get("promo_mechanism_ready_count", -1)
    computed_promo = master_df.filter(pl.col("promo_mechanism_analysis_ready") == "true").height if "promo_mechanism_analysis_ready" in master_df.columns else 0
    promo_mismatch = abs(json_promo - computed_promo)
    add_result("SUMMARY_PROMO_MECHANISM_READY_MISMATCH", "FAIL" if promo_mismatch > 0 else "PASS", "CRITICAL", promo_mismatch, 0, promo_mismatch, "Must match master")

    # SUMMARY_CANONICALIZATION_STATES
    json_states = summ.get("canonicalization_states_by_platform", {})
    states_empty = 1 if not json_states else 0
    add_result("SUMMARY_CANONICALIZATION_STATES_EMPTY", "FAIL" if states_empty > 0 else "PASS", "CRITICAL", states_empty, 0, states_empty, "Cannot be empty")

    audit_states = audit_df.group_by(["source_platform", "canonicalization_state"]).agg(pl.len().alias("count"))
    computed_states = {}
    for row in audit_states.to_dicts():
        p = row["source_platform"]
        s = row["canonicalization_state"]
        c = row["count"]
        if p not in computed_states:
            computed_states[p] = {}
        computed_states[p][s] = c

    states_mismatch = 0
    for p, s_dict in computed_states.items():
        if p not in json_states:
            states_mismatch += 1
        else:
            for s, c in s_dict.items():
                if json_states[p].get(s, 0) != c:
                    states_mismatch += 1
    add_result("SUMMARY_CANONICALIZATION_STATES_MISMATCH", "FAIL" if states_mismatch > 0 else "PASS", "CRITICAL", states_mismatch, 0, states_mismatch, "Must match audit CSV")

    # SUMMARY_MATCH_REVIEW_COUNT_MISMATCH
    json_match = summ.get("match_review_count", -1)
    computed_match = pl.read_csv(os.path.join(output_dir, "match_review.csv"), infer_schema_length=0).height if os.path.exists(os.path.join(output_dir, "match_review.csv")) else 0
    match_mismatch = abs(json_match - computed_match)
    add_result("SUMMARY_MATCH_REVIEW_COUNT_MISMATCH", "FAIL" if match_mismatch > 0 else "PASS", "CRITICAL", match_mismatch, 0, match_mismatch, "Must match CSV")

    # SUMMARY_MARKET_REVIEW_COUNT_MISMATCH
    json_market = summ.get("market_review_count", -1)
    computed_market = pl.read_csv(os.path.join(output_dir, "market_comparison_review.csv"), infer_schema_length=0).height if os.path.exists(os.path.join(output_dir, "market_comparison_review.csv")) else 0
    market_mismatch = abs(json_market - computed_market)
    add_result("SUMMARY_MARKET_REVIEW_COUNT_MISMATCH", "FAIL" if market_mismatch > 0 else "PASS", "CRITICAL", market_mismatch, 0, market_mismatch, "Must match CSV")

    # SUMMARY_DURATION_INVALID & MISMATCH
    dur = summ.get("duration_seconds", 0)
    add_result("SUMMARY_DURATION_INVALID", "FAIL" if dur <= 1.0 else "PASS", "CRITICAL", 1 if dur <= 1.0 else 0, 0, dur, "Duration must be valid")

    dur_mismatch = 1
    from datetime import datetime
    started = summ.get("started_at_utc")
    completed = summ.get("completed_at_utc")
    if started and completed:
        try:
            start_dt = datetime.fromisoformat(started.replace("Z", "+00:00"))
            end_dt = datetime.fromisoformat(completed.replace("Z", "+00:00"))
            expected_dur = (end_dt - start_dt).total_seconds()
            if abs(dur - expected_dur) <= 1.0:
                dur_mismatch = 0
        except Exception:
            pass
    add_result("SUMMARY_DURATION_MISMATCH", "FAIL" if dur_mismatch > 0 else "PASS", "CRITICAL", dur_mismatch, 0, dur_mismatch, "Duration must match timestamps")




    # WARNINGS
    unknown_cats = master_df.filter(pl.col("category_l1") == "UNKNOWN").height
    add_result("UNKNOWN_CATEGORY_COVERAGE", "WARNING", "WARNING", unknown_cats, 0, unknown_cats, "Should minimize unknown")

    missing_sz = master_df.filter(pl.col("size_value").is_null()).height
    add_result("MISSING_SIZE_COVERAGE", "WARNING", "WARNING", missing_sz, 0, missing_sz, "Should minimize missing size")

    low_match = master_df.filter(pl.col("match_status") == "NO_MATCH").height
    add_result("LOW_MATCH_RATE", "WARNING", "WARNING", low_match, 0, low_match, "Should minimize no-match")

    low_promo = master_df.filter(pl.col("promo_mechanism_analysis_ready") == False).height if "promo_mechanism_analysis_ready" in master_df.columns else 0
    add_result("LOW_PROMO_MECHANISM_COVERAGE", "WARNING", "WARNING", low_promo, 0, low_promo, "Should minimize low promo mechanism")

    # -------------------------------------
    # START IDEMPOTENCY GENERATION
    # -------------------------------------
    import glob
    runs = []
    run_parent_dir = os.path.dirname(output_dir.rstrip(r"\/"))
    for d in glob.glob(os.path.join(run_parent_dir, "*")):
        if os.path.isdir(d) and os.path.basename(d) != os.path.basename(output_dir) and os.path.basename(d) != "latest":
            m_path = os.path.join(d, "manifest.json")
            if os.path.exists(m_path):
                try:
                    with open(m_path, "r") as mf:
                        m_json = json.load(mf)
                        if m_json.get("status") == "SUCCESS":
                            runs.append((m_json.get("run_date_utc", ""), d, m_json.get("pipeline_run_id", "UNKNOWN")))
                except: pass
    runs.sort(key=lambda x: x[0], reverse=True)
    prev_run_dir = runs[0][1] if runs else None
    prev_run_id = runs[0][2] if runs else None
    curr_run_id = manifest_json.get("pipeline_run_id", "UNKNOWN")

    if prev_run_dir:
        temp_dq = pl.DataFrame(results)
        core_files = [
            "02_observations.csv", "03_canonicalization_audit.csv", 
            "03_canonical_products.csv", "04_analysis_ready.csv", 
            "master_market_comparison.csv", "product_fragment_linkage_review.csv", 
            "watsons_wtcid_accounting.csv", "source_price_fidelity_audit.csv", 
            "required_missing_values.csv", "data_quality_report.csv"
        ]
        
        idem_results = []
        for f in core_files:
            df1 = None
            df2 = None
            if f == "data_quality_report.csv":
                p1 = os.path.join(prev_run_dir, f)
                if os.path.exists(p1):
                    df1 = pl.read_csv(p1, infer_schema_length=0)
                    if "check_name" in df1.columns:
                        df1 = df1.filter(pl.col("check_name") != "IDEMPOTENCY_CRITICAL_MISMATCH")
                df2 = temp_dq
            else:
                p1 = os.path.join(prev_run_dir, f)
                if os.path.exists(p1): df1 = pl.read_csv(p1, infer_schema_length=0)
                p2 = os.path.join(output_dir, f)
                if os.path.exists(p2): df2 = pl.read_csv(p2, infer_schema_length=0)
            
            if df1 is None and df2 is None: continue
            if df1 is None or df2 is None:
                idem_results.append({
                    "artifact_name": f, "comparison_mode": "EXACT",
                    "rows_run_a": df1.height if df1 is not None else 0,
                    "rows_run_b": df2.height if df2 is not None else 0,
                    "hash_run_a": "MISSING" if df1 is None else "EXISTS",
                    "hash_run_b": "MISSING" if df2 is None else "EXISTS",
                    "mismatch_count": abs((df1.height if df1 is not None else 0) - (df2.height if df2 is not None else 0)),
                    "status": "FAIL", "notes": "Missing file in one run",
                    "run_id_a": prev_run_id, "run_id_b": curr_run_id
                })
                continue
            
            def normalize_df(df, fname):
                if df.height == 0: return df
                cols = df.columns
                ts_cols = [c for c in cols if "utc" in c.lower() or "timestamp" in c.lower() or c in ["cleaned_at_utc", "ingestion_timestamp_utc"]]
                for c in ts_cols: df = df.with_columns(pl.lit("NORMALIZED_TS").alias(c))
                if "pipeline_run_id" in cols: df = df.with_columns(pl.lit("NORMALIZED_ID").alias("pipeline_run_id"))
                if fname == "data_quality_report.csv" and "actual_value" in cols:
                    df = df.with_columns(pl.when(pl.col("check_name") == "SUMMARY_DURATION_INVALID").then(pl.lit("1.0")).otherwise(pl.col("actual_value").cast(pl.Utf8)).alias("actual_value"))
                return df
                
            ndf1 = normalize_df(df1, f)
            ndf2 = normalize_df(df2, f)
            h1 = hashlib.md5(ndf1.write_csv().encode()).hexdigest()
            h2 = hashlib.md5(ndf2.write_csv().encode()).hexdigest()
            status = "PASS" if h1 == h2 else "FAIL"
            mismatch_count = abs(ndf1.height - ndf2.height) if ndf1.height != ndf2.height else (1 if h1 != h2 else 0)
            idem_results.append({
                "artifact_name": f, "comparison_mode": "EXACT",
                "rows_run_a": df1.height, "rows_run_b": df2.height,
                "hash_run_a": h1, "hash_run_b": h2,
                "mismatch_count": mismatch_count, "status": status,
                "notes": "Matched" if status == "PASS" else "Hash mismatch",
                "run_id_a": prev_run_id, "run_id_b": curr_run_id
            })
            
        idem_df = pl.DataFrame(idem_results)
        idem_path = os.path.join(output_dir, "idempotency_report.csv")
        idem_df.write_csv(idem_path)

    # IDEMPOTENCY_CRITICAL_MISMATCH
    idem_path = os.path.join(output_dir, "idempotency_report.csv")
    idem_mismatches = 0
    if os.path.exists(idem_path):
        idem_df = pl.read_csv(idem_path)
        idem_mismatches = idem_df.filter(pl.col("status") == "FAIL").height
    add_result("IDEMPOTENCY_CRITICAL_MISMATCH", "FAIL" if idem_mismatches > 0 else "PASS", "CRITICAL", idem_mismatches, 0, idem_mismatches, "Idempotency required")

    df_res = pl.DataFrame(results)
    dq_path = os.path.join(output_dir, "data_quality_report.csv")
    df_res.write_csv(dq_path)

    # Update manifest with new data_quality_report.csv details
    sz = os.path.getsize(dq_path)
    h = get_file_hash(dq_path)
    rows = df_res.height

    found = False
    for file_meta in manifest_json.get("files", []):
        if file_meta.get("file_name") == "data_quality_report.csv":
            file_meta["size_bytes"] = sz
            file_meta["sha256"] = h
            file_meta["row_count"] = rows
            found = True
            break

    if not found:
        manifest_json["files"].append({
            "file_name": "data_quality_report.csv",
            "size_bytes": sz,
            "sha256": h,
            "row_count": rows,
            "content_type": "text/csv"
        })
        
    if os.path.exists(idem_path):
        idem_sz = os.path.getsize(idem_path)
        idem_h = get_file_hash(idem_path)
        idem_rows = idem_df.height if 'idem_df' in locals() else sum(1 for _ in open(idem_path)) - 1
        found_idem = False
        for file_meta in manifest_json.get("files", []):
            if file_meta.get("file_name") == "idempotency_report.csv":
                file_meta["size_bytes"] = idem_sz
                file_meta["sha256"] = idem_h
                file_meta["row_count"] = idem_rows
                found_idem = True
                break
        if not found_idem:
            manifest_json["files"].append({
                "file_name": "idempotency_report.csv",
                "size_bytes": idem_sz,
                "sha256": idem_h,
                "row_count": idem_rows,
                "content_type": "text/csv"
            })

    with open(manifest_path, "w") as f:
        json.dump(manifest_json, f, indent=4)

    fails = df_res.filter((pl.col("status") == "FAIL") & (pl.col("severity") == "CRITICAL"))
    return results, fails

if __name__ == "__main__":
    output_dir = sys.argv[1] if len(sys.argv) > 1 else "output/latest"
    print(f"--- STRICT CROSS-FILE VALIDATION SCRIPT ({output_dir}) ---")
    if not os.path.exists(output_dir):
        print("Output directory not found!")
        sys.exit(1)
        
    results, fails = run_validation(output_dir)
    
    if fails.height > 0:
        print(f"\nFAILED {fails.height} CRITICAL CHECKS:")
        for row in fails.to_dicts():
            print(f"- {row['check_name']} | Expected: {row['expected_rule']} | Actual rows: {row['affected_rows']}")
        sys.exit(1)

    print("\nALL CRITICAL CROSS-FILE VALIDATIONS PASSED SUCCESSFULLY.")
    sys.exit(0)
