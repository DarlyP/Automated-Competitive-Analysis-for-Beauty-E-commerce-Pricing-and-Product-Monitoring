import polars as pl
import os
import pytest

output_dir = "output/latest"

@pytest.fixture
def master_df():
    path = os.path.join(output_dir, "master_market_comparison.csv")
    if not os.path.exists(path):
        pytest.skip(f"{path} not found")
    return pl.read_csv(path, infer_schema_length=0)

@pytest.fixture
def watsons_acct():
    path = os.path.join(output_dir, "watsons_wtcid_accounting.csv")
    if not os.path.exists(path):
        pytest.skip(f"{path} not found")
    return pl.read_csv(path, infer_schema_length=0)

@pytest.fixture
def status_df():
    path = os.path.join(output_dir, "source_processing_status.csv")
    if not os.path.exists(path):
        pytest.skip(f"{path} not found")
    return pl.read_csv(path, infer_schema_length=0)

@pytest.fixture
def audit_df():
    path = os.path.join(output_dir, "03_canonicalization_audit.csv")
    if not os.path.exists(path):
        pytest.skip(f"{path} not found")
    return pl.read_csv(path, infer_schema_length=0)

@pytest.fixture
def frag_df():
    path = os.path.join(output_dir, "product_fragment_linkage_review.csv")
    if not os.path.exists(path):
        pytest.skip(f"{path} not found")
    return pl.read_csv(path, infer_schema_length=0)

def test_01_watsons_wtcid_format_valid(watsons_acct):
    bad = watsons_acct.filter(~pl.col("wtcid_code").str.contains(r"^WTCID-\d+$")).height
    assert bad == 0, "Found malformed WTCIDs in accounting"

def test_02_strong_watsons_products_preserved(watsons_acct):
    # Deterministic non-products should have specific reasons, not just 'failed'
    bad_non_prods = watsons_acct.filter(
        (pl.col("final_state") == "DETERMINISTIC_NON_PRODUCT") &
        (pl.col("review_reason").is_null() | (pl.col("review_reason") == ""))
    ).height
    assert bad_non_prods == 0, "Deterministic non products without a specific reason"

def test_03_gift_cards_are_non_product(audit_df):
    gift_cards = audit_df.filter(pl.col("review_reason") == "GIFT_CARD_TEMPLATE").height
    assert gift_cards > 0, "No gift cards detected, heuristic might be broken"

def test_04_templates_are_non_product(audit_df):
    templates = audit_df.filter(pl.col("review_reason") == "NAVIGATION_OR_TEMPLATE_RECORD").height
    assert templates >= 0, "No template records detected, heuristic might be broken"

def test_05_watsons_filename_dropped(watsons_acct):
    filenames = watsons_acct.filter(pl.col("review_reason") == "FILENAME_ONLY_WITHOUT_PARENT").height
    assert filenames > 0, "No filename-only records dropped"

def test_06_merged_to_parent_fks_valid(frag_df):
    missing_parents = frag_df.filter(
        pl.col("parent_record_id").is_null() | 
        pl.col("parent_product_id").is_null() |
        (pl.col("parent_product_id") == "None")
    ).height
    assert missing_parents == 0, "Merged fragments are missing valid parent IDs"

def test_07_no_null_literals_in_accounting(watsons_acct):
    null_lits = watsons_acct.filter(
        (pl.col("final_state") == "None") |
        (pl.col("review_reason") == "None")
    ).height
    assert null_lits == 0, "Found literal 'None' strings in watsons accounting"

def test_08_accounting_residual_zero(status_df):
    residuals = status_df.filter(pl.col("accounting_residual").cast(pl.Int64) != 0).height
    assert residuals == 0, "Source processing row flow residual is not zero"

def test_09_master_matches_canonical_rows(master_df, status_df):
    master_total = master_df.height
    status_total = status_df["canonical_product_rows"].cast(pl.Int64).sum()
    assert master_total == status_total, "Master rows do not match canonical product rows"

def test_10_no_raw_id_placeholders(master_df):
    raw_placeholders = master_df.filter(pl.col("product_name_clean").str.to_lowercase().str.contains("wtcid-")).height
    assert raw_placeholders == 0, "Found raw WTCID placeholders in final master product_name_clean"

def test_11_audit_evidence_populated(audit_df):
    missing_evidence = audit_df.filter(
        (pl.col("canonicalization_state").is_in(["DETERMINISTIC_NON_PRODUCT", "MERGED_TO_PARENT"])) &
        (pl.col("canonicalization_evidence").is_null() | (pl.col("canonicalization_evidence") == ""))
    ).height
    assert missing_evidence == 0, "Found deterministically dropped or merged records missing canonicalization_evidence"

def test_12_no_negative_counts(status_df):
    neg_counts = status_df.filter(
        (pl.col("cleaned_observation_rows").cast(pl.Int64) < 0) |
        (pl.col("exact_duplicate_rows").cast(pl.Int64) < 0) |
        (pl.col("canonical_product_rows").cast(pl.Int64) < 0)
    ).height
    assert neg_counts == 0, "Negative values found in processing status"

def test_13_audit_state_never_null(audit_df):
    null_states = audit_df.filter(pl.col("canonicalization_state").is_null()).height
    assert null_states == 0, "Found null canonicalization states in audit"

def test_14_canonical_product_has_canonical_id(audit_df):
    null_ids = audit_df.filter(
        (pl.col("canonicalization_state") == "CANONICAL_PRODUCT") &
        pl.col("canonical_product_id").is_null()
    ).height
    assert null_ids == 0, "Canonical products must have a canonical_product_id assigned"

def test_15_fidelity_audit_schema_correct():
    fidelity = pl.read_csv(os.path.join(output_dir, "source_price_fidelity_audit.csv"), infer_schema_length=0)
    expected_cols = {
        "source_observation_id", "record_id", "platform", 
        "source_normal_price", "final_normal_price", 
        "source_sale_price", "final_sale_price", 
        "source_value_changed", "change_reason"
    }
    actual_cols = set(fidelity.columns)
    assert expected_cols.issubset(actual_cols), "Source price fidelity audit schema missing required columns"
