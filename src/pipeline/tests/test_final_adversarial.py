import polars as pl
import os
import pytest

OUTPUT_DIR = "output/latest"

@pytest.fixture
def run_dir():
    assert os.path.exists(OUTPUT_DIR), "Pipeline has not run, output/latest missing"
    return OUTPUT_DIR

def test_no_negative_counts(run_dir):
    status = pl.read_csv(os.path.join(run_dir, "source_processing_status.csv"), infer_schema_length=0)
    for col in status.columns:
        if "rows" in col or "count" in col:
            assert (status[col].cast(pl.Int64) < 0).sum() == 0, f"Negative count in {col}"

def test_residual_is_zero(run_dir):
    status = pl.read_csv(os.path.join(run_dir, "source_processing_status.csv"), infer_schema_length=0)
    assert (status["accounting_residual"].cast(pl.Int64) != 0).sum() == 0, "Non-zero residual in row flow"

def test_wtcid_format(run_dir):
    acct = pl.read_csv(os.path.join(run_dir, "watsons_wtcid_accounting.csv"), infer_schema_length=0)
    if acct.height > 0:
        bad = acct.filter(~pl.col("wtcid_code").str.contains(r"^WTCID-\d+$"))
        assert bad.height == 0, f"Found {bad.height} bad WTCID formats"

def test_merged_parents_are_canonical(run_dir):
    frag_df = pl.read_csv(os.path.join(run_dir, "product_fragment_linkage_review.csv"), infer_schema_length=0)
    audit_df = pl.read_csv(os.path.join(run_dir, "03_canonicalization_audit.csv"), infer_schema_length=0)
    canonical_product_ids = audit_df.filter(pl.col("canonicalization_state") == "CANONICAL_PRODUCT")["canonical_product_id"].drop_nulls().to_list()
    
    if "parent_product_id" in frag_df.columns:
        invalid_fks = frag_df.filter(~pl.col("parent_product_id").is_in(canonical_product_ids))
        assert invalid_fks.height == 0, f"Found {invalid_fks.height} merged fragments with invalid parent FKs"

def test_wtcid_canonical_set_matching(run_dir):
    audit_df = pl.read_csv(os.path.join(run_dir, "03_canonicalization_audit.csv"), infer_schema_length=0)
    acct_df = pl.read_csv(os.path.join(run_dir, "watsons_wtcid_accounting.csv"), infer_schema_length=0)
    
    canonical_watsons_audit = audit_df.filter((pl.col("source_platform") == "WATSONS") & pl.col("canonical_product_key").str.contains(r"^WTCID-\d+$") & (pl.col("canonicalization_state") == "CANONICAL_PRODUCT"))["canonical_product_key"].unique().to_list()
    acct_canonical = acct_df.filter(pl.col("final_state") == "CANONICAL_PRODUCT")["wtcid_code"].to_list()
    
    mismatch = set(canonical_watsons_audit) ^ set(acct_canonical)
    assert len(mismatch) == 0, f"WTCID sets do not match, diff: {len(mismatch)}"
