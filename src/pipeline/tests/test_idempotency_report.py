import os
import json
import pytest
import shutil
import polars as pl
from src.pipeline import run
from validate_output import get_file_hash

def test_idempotency_report_generation(tmp_path):
    from src.config import config
    
    # Run 1
    run1_id, _ = run()
    run1_dir = config.runs_dir / run1_id
    
    # Run 2
    run2_id, _ = run()
    run2_dir = config.runs_dir / run2_id
    
    idem_path = run2_dir / "idempotency_report.csv"
    assert idem_path.exists(), "idempotency_report.csv must exist after the second run"
    
    # manifest check
    with open(run2_dir / "manifest.json", "r") as f:
        manifest = json.load(f)
    files_in_manifest = [x["file_name"] for x in manifest.get("files", [])]
    assert "idempotency_report.csv" in files_in_manifest, "Must be listed in manifest.json"
    
    # summary check
    with open(run2_dir / "pipeline_run_summary.json", "r") as f:
        summary = json.load(f)
    assert "idempotency_report.csv" in summary.get("output_files", []), "Must be listed in pipeline summary output_files"
    
    # every critical idempotency row is PASS
    idem_df = pl.read_csv(idem_path)
    failures = idem_df.filter(pl.col("status") == "FAIL")
    assert failures.height == 0, f"Expected all PASS, found failures:\n{failures}"
    
    # all six review files are byte-identical
    review_files = [
        "brand_alias_review.csv", "proposed_brand_aliases.csv", 
        "category_mapping_review.csv", "missing_value_summary.csv", 
        "source_processing_status.csv", "unmapped_category_patterns.csv"
    ]
    for rf in review_files:
        f1 = run1_dir / rf
        f2 = run2_dir / rf
        assert f1.exists() and f2.exists()
        h1 = get_file_hash(f1)
        h2 = get_file_hash(f2)
        assert h1 == h2, f"{rf} is not byte-identical between runs"
        
    # changing a critical artifact causes the persisted report and validator to fail
    # Let's tamper with the 2nd run's 04_analysis_ready.csv and re-run validation on run2
    target_file = run2_dir / "04_analysis_ready.csv"
    tamper_df = pl.read_csv(target_file, infer_schema_length=0)
    # Just add a dummy row matching the schema
    dummy_row = {col: "TAMPERED" for col in tamper_df.columns}
    tamper_df = pl.concat([tamper_df, pl.DataFrame([dummy_row])])
    tamper_df.write_csv(target_file)
    
    # Run validation directly
    from validate_output import run_validation
    _, dq_fails2_tampered = run_validation(str(run2_dir))
    
    # Check that IDEMPOTENCY_CRITICAL_MISMATCH is in the failures
    dq_fail_df = pl.DataFrame(dq_fails2_tampered)
    crit_fail = dq_fail_df.filter((pl.col("check_name") == "IDEMPOTENCY_CRITICAL_MISMATCH") & (pl.col("status") == "FAIL"))
    assert crit_fail.height > 0, "Validator should have failed IDEMPOTENCY_CRITICAL_MISMATCH after tampering"
    
    # Check that the persisted idempotency_report.csv has the failure
    idem_path_tampered = run2_dir / "idempotency_report.csv"
    idem_df_tampered = pl.read_csv(idem_path_tampered)
    fail_row = idem_df_tampered.filter((pl.col("artifact_name") == "04_analysis_ready.csv") & (pl.col("status") == "FAIL"))
    assert fail_row.height > 0, "Idempotency report should have marked 04_analysis_ready.csv as FAIL"

