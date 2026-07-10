import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
import polars as pl
import pytest
from src.pipeline import run

def test_legacy_schema_not_present():
    """Ensure data_quality_report.csv uses the new schema, not the legacy one."""
    run_id, dq = run()
    out_dir = f"output/runs/{run_id}"
    dq_path = os.path.join(out_dir, "data_quality_report.csv")
    
    assert os.path.exists(dq_path)
    df = pl.read_csv(dq_path, infer_schema_length=0)
    columns = df.columns
    
    assert "metric_name" not in columns, "Legacy schema column metric_name found!"
    assert "metric_value" not in columns, "Legacy schema column metric_value found!"
    
    expected_cols = [
        "check_name", "status", "severity", "affected_rows", 
        "threshold", "actual_value", "expected_rule", 
        "platform", "affected_percentage", "recommended_action", 
        "pipeline_run_id"
    ]
    for col in expected_cols:
        assert col in columns, f"Missing required column {col} in DQ report"

def test_dq_checks_present():
    """Ensure all required critical cross-file validation checks are present."""
    run_id, dq = run()
    out_dir = f"output/runs/{run_id}"
    df = pl.read_csv(os.path.join(out_dir, "data_quality_report.csv"), infer_schema_length=0)
    
    checks = set(df["check_name"].to_list())
    required_checks = {
        "MANIFEST_HASH_MISMATCH",
        "NULL_SOURCE_OBSERVATION_ID",
        "NULL_RECORD_ID",
        "MERGED_PARENT_SOURCE_OBSERVATION_FK_FAILURE",
        "WTCID_STATE_FIELD_HYGIENE_VIOLATION",
        "NEGATIVE_PROCESSING_COUNT",
        "SOURCE_PRICE_MUTATION",
        "REQUIRED_MISSING_RECONCILIATION",
        "SUMMARY_COUNT_MISMATCH"
    }
    
    missing = required_checks - checks
    assert not missing, f"Missing critical checks in DQ report: {missing}"

def test_idempotency_and_determinism_schema():
    """Ensure idempotency_report.csv is generated and uses the 11-column schema with no failures."""
    import subprocess
    
    run_id_1, _ = run()
    subprocess.run(["python", "validate_output.py", f"output/runs/{run_id_1}"])
    
    run_id_2, _ = run()
    subprocess.run(["python", "validate_output.py", f"output/runs/{run_id_2}"])
    
    res = subprocess.run(["python", "idempotency_check.py", "--compare-only", run_id_1, run_id_2], capture_output=True, text=True)
    assert res.returncode == 0, f"Idempotency check failed: {res.stdout}"
    
    idem_path = "output/latest/idempotency_report.csv"
    assert os.path.exists(idem_path), "idempotency_report.csv was not generated"
    
    df = pl.read_csv(idem_path, infer_schema_length=0)
    assert "metric" not in df.columns, "Legacy schema 'metric' found in idempotency_report.csv"
    assert "check_name" in df.columns, "New schema 'check_name' missing in idempotency_report.csv"
    assert "actual_value" in df.columns, "New schema 'actual_value' missing in idempotency_report.csv"
    
    fails = df.filter(pl.col("status") == "FAIL")
    assert fails.height == 0, "Idempotency failures found"
