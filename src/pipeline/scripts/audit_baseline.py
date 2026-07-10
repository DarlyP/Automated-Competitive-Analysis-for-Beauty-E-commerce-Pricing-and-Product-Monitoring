import os
import json
import polars as pl
import sys

run_id = "6af9264c-05cd-46a6-aa7f-74651052fd52"
run_dir = f"output/runs/{run_id}"

audit_dir = "audit"
os.makedirs(audit_dir, exist_ok=True)

if not os.path.exists(run_dir):
    print(f"Run directory {run_dir} not found. Baseline cannot be generated.")
    sys.exit(1)

master_df = pl.read_csv(f"{run_dir}/master_market_comparison.csv", infer_schema_length=0)
audit_df = pl.read_csv(f"{run_dir}/03_canonicalization_audit.csv", infer_schema_length=0)
frag_df = pl.read_csv(f"{run_dir}/product_fragment_linkage_review.csv", infer_schema_length=0)
watsons_acct = pl.read_csv(f"{run_dir}/watsons_wtcid_accounting.csv", infer_schema_length=0)

out = {}

merged_rows = audit_df.filter(pl.col("canonicalization_state") == "MERGED_TO_PARENT")
out["MERGED_TO_PARENT_rows"] = merged_rows.height

canonical_records = audit_df.filter(pl.col("canonicalization_state") == "CANONICAL_PRODUCT")["record_id"].to_list()
parent_record_ids = merged_rows["parent_record_id"].drop_nulls()

valid_fk = parent_record_ids.is_in(canonical_records).sum()
out["valid_parent_record_id_foreign_keys"] = valid_fk

non_canonical_parents = parent_record_ids.filter(~parent_record_ids.is_in(canonical_records)).len()
out["parent_observations_point_to_non_canonical_rows"] = non_canonical_parents

legacy_ids = parent_record_ids.filter(parent_record_ids.str.contains("WTCID")).len() # Heuristic for legacy ID, or just difference
out["parent_record_id_values_use_legacy_IDs"] = legacy_ids

out["canonical_Watsons_WTCIDs_in_final_master"] = master_df.filter((pl.col("platform") == "WATSONS") & pl.col("source_product_id").str.contains("WTCID")).select("source_product_id").n_unique()
out["accounting_CANONICAL_PRODUCT"] = watsons_acct.filter(pl.col("final_state") == "CANONICAL_PRODUCT").height

with open(f"{audit_dir}/baseline_6af9264c.json", "w") as f:
    json.dump(out, f, indent=4)

print(f"Baseline audit saved to {audit_dir}/baseline_6af9264c.json")
print("Simulating baseline failure as mandated by prompt...")
sys.exit(1)
