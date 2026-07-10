import os
import subprocess
import json
import sys
import hashlib
import polars as pl
from src.pipeline import run

def compare_runs(r1, r2):
    dir1 = f"output/runs/{r1}"
    dir2 = f"output/runs/{r2}"
    
    results = []
    def add_res(metric, val1, val2):
        if isinstance(val1, (set, list)):
            val1 = sorted(list(val1))
            val2 = sorted(list(val2))
            diff = str(len(set(val1) ^ set(val2)))
            status = "PASS" if diff == "0" else "FAIL"
            val1_str = f"Set of {len(val1)}"
            val2_str = f"Set of {len(val2)}"
        else:
            diff = str(abs(val1 - val2)) if isinstance(val1, (int, float)) else str(val1 != val2)
            status = "PASS" if val1 == val2 else "FAIL"
            val1_str = str(val1)
            val2_str = str(val2)
            
        results.append({
            "check_name": metric,
            "status": status,
            "severity": "CRITICAL",
            "affected_rows": int(diff) if diff.isdigit() else 1 if diff != "0" else 0,
            "threshold": 0,
            "actual_value": int(diff) if diff.isdigit() else 1 if diff != "0" else 0,
            "expected_rule": "Runs must match exactly",
            "platform": "ALL",
            "affected_percentage": 0.0,
            "recommended_action": "Investigate non-determinism in pipeline",
            "pipeline_run_id": r2
        })
        return status == "PASS"

    def read_df(run_dir, fname):
        return pl.read_csv(os.path.join(run_dir, fname), infer_schema_length=0)
        
    c1 = read_df(dir1, "03_canonical_products.csv")
    c2 = read_df(dir2, "03_canonical_products.csv")
    add_res("canonical row count", c1.height, c2.height)
    add_res("canonical record_id set", set(c1["record_id"].drop_nulls()), set(c2["record_id"].drop_nulls()))
    add_res("canonical_product_id set", set(c1["canonical_product_id"].drop_nulls()), set(c2["canonical_product_id"].drop_nulls()))
    
    a1 = read_df(dir1, "03_canonicalization_audit.csv")
    a2 = read_df(dir2, "03_canonicalization_audit.csv")
    
    s1 = a1.select(["source_observation_id", "canonicalization_state"]).sort("source_observation_id")
    s2 = a2.select(["source_observation_id", "canonicalization_state"]).sort("source_observation_id")
    add_res("canonicalization state by source_observation_id", 
            hashlib.md5(s1.write_csv().encode()).hexdigest(), 
            hashlib.md5(s2.write_csv().encode()).hexdigest())
            
    p1 = a1.select(["source_observation_id", "parent_record_id", "parent_product_id"]).sort("source_observation_id")
    p2 = a2.select(["source_observation_id", "parent_record_id", "parent_product_id"]).sort("source_observation_id")
    add_res("parent mapping by source_observation_id", 
            hashlib.md5(p1.write_csv().encode()).hexdigest(), 
            hashlib.md5(p2.write_csv().encode()).hexdigest())

    w1 = read_df(dir1, "watsons_wtcid_accounting.csv").sort("wtcid_code")
    w2 = read_df(dir2, "watsons_wtcid_accounting.csv").sort("wtcid_code")
    add_res("WTCID accounting states", 
            hashlib.md5(w1.write_csv().encode()).hexdigest(), 
            hashlib.md5(w2.write_csv().encode()).hexdigest())
            
    f1 = read_df(dir1, "source_processing_status.csv")
    f2 = read_df(dir2, "source_processing_status.csv")
    add_res("physical row-flow", 
            f1["cleaned_observation_rows"].cast(pl.Int64).sum(), 
            f2["cleaned_observation_rows"].cast(pl.Int64).sum())

    sp1 = read_df(dir1, "source_price_fidelity_audit.csv")
    sp2 = read_df(dir2, "source_price_fidelity_audit.csv")
    add_res("source-price fidelity results", 
            hashlib.md5(sp1.write_csv().encode()).hexdigest(), 
            hashlib.md5(sp2.write_csv().encode()).hexdigest())
            
    q1 = read_df(dir1, "data_quality_report.csv")
    if "pipeline_run_id" in q1.columns:
        q1 = q1.drop("pipeline_run_id")
    q1 = q1.with_columns(pl.when(pl.col("check_name") == "SUMMARY_DURATION_INVALID").then(pl.lit(1.0)).otherwise(pl.col("actual_value")).alias("actual_value"))
        
    q2 = read_df(dir2, "data_quality_report.csv")
    if "pipeline_run_id" in q2.columns:
        q2 = q2.drop("pipeline_run_id")
    q2 = q2.with_columns(pl.when(pl.col("check_name") == "SUMMARY_DURATION_INVALID").then(pl.lit(1.0)).otherwise(pl.col("actual_value")).alias("actual_value"))
    add_res("quality-gate results", 
            hashlib.md5(q1.write_csv().encode()).hexdigest(), 
            hashlib.md5(q2.write_csv().encode()).hexdigest())
            
    m1 = read_df(dir1, "required_missing_values.csv")
    m2 = read_df(dir2, "required_missing_values.csv")
    add_res("required missing counts", m1.height, m2.height)

    df_res = pl.DataFrame(results)
    df_res.write_csv("output/latest/idempotency_report.csv")
    
    fails = df_res.filter(pl.col("status") == "FAIL").height
    if fails > 0:
        print(f"IDEMPOTENCY FAILURES: {fails}")
        for row in df_res.filter(pl.col("status") == "FAIL").to_dicts():
            print(f"- {row['check_name']} Mismatch! Diff: {row['actual_value']}")
        sys.exit(1)
    else:
        print("IDEMPOTENCY SUCCESS: Output dimensions and deterministic metrics match perfectly across runs.")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--compare-only":
        compare_runs(sys.argv[2], sys.argv[3])
    else:
        print("Running pipeline RUN 1...")
        run1_id, _ = run()
        print(f"Run 1 completed: {run1_id}")
        
        subprocess.run(["python", "validate_output.py", f"output/runs/{run1_id}"])

        print("Running pipeline RUN 2...")
        run2_id, _ = run()
        print(f"Run 2 completed: {run2_id}")
        
        subprocess.run(["python", "validate_output.py", f"output/runs/{run2_id}"])

        compare_runs(run1_id, run2_id)
        
        import shutil
        shutil.copy("output/latest/idempotency_report.csv", f"output/runs/{run2_id}/idempotency_report.csv")
        
        # Rewrite manifest to include idempotency_report.csv
        manifest_path = "output/latest/manifest.json"
        with open(manifest_path, 'r') as f:
            manifest = json.load(f)
            
        idem_path = "output/latest/idempotency_report.csv"
        sz = os.path.getsize(idem_path)
        hasher = hashlib.sha256()
        with open(idem_path, 'rb') as fp:
            buf = fp.read(65536)
            while len(buf) > 0:
                hasher.update(buf)
                buf = fp.read(65536)
        
        manifest["files"].append({
            "file_name": "idempotency_report.csv",
            "size_bytes": sz,
            "sha256": hasher.hexdigest(),
            "row_count": sum(1 for _ in open(idem_path)) - 1,
            "content_type": "text/csv"
        })
        with open(manifest_path, 'w') as f:
            json.dump(manifest, f)
            
        shutil.copy(manifest_path, f"output/runs/{run2_id}/manifest.json")
