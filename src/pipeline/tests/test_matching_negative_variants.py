import os
import shutil
import tempfile
import subprocess
import pytest
import polars as pl
import json
import csv
from pathlib import Path

VALIDATE_SCRIPT = "validate_output.py"
PIPELINE_SCRIPT = "run_pipeline.py"

def mutate_csv_cell_atomic(
    path: Path,
    *,
    target_row_index: int,
    column_name: str,
    replacement: str,
) -> None:
    temp_path = path.with_suffix(path.suffix + ".tmp")

    with path.open("r", newline="", encoding="utf-8-sig") as src, \
         temp_path.open("w", newline="", encoding="utf-8") as dst:
        reader = csv.DictReader(src)

        if reader.fieldnames is None:
            raise AssertionError(f"No CSV header: {path}")

        if column_name not in reader.fieldnames:
            raise AssertionError(
                f"Column {column_name} is missing from {path}"
            )

        writer = csv.DictWriter(dst, fieldnames=reader.fieldnames)
        writer.writeheader()

        mutated = False
        for index, row in enumerate(reader):
            if index == target_row_index:
                row[column_name] = replacement
                mutated = True
            writer.writerow(row)

    if not mutated:
        temp_path.unlink(missing_ok=True)
        raise AssertionError(
            f"Could not mutate row {target_row_index} in {path}"
        )

    os.replace(temp_path, path)

def hardlink_copytree(src: Path, dst: Path) -> None:
    def link_or_copy(source: str, destination: str) -> str:
        try:
            os.link(source, destination)
        except OSError:
            shutil.copy2(source, destination)
        return destination

    shutil.copytree(src, dst, copy_function=link_or_copy)

@pytest.fixture(scope="module")
def valid_run_dir():
    # Run the pipeline once to get a valid fixture
    proc = subprocess.run(["python", PIPELINE_SCRIPT], capture_output=True, text=True)
    assert proc.returncode == 0, f"Pipeline failed to run: {proc.stderr}"
    
    # Get the latest run ID from output/runs
    runs_dir = "output/runs"
    runs = [d for d in os.listdir(runs_dir) if os.path.isdir(os.path.join(runs_dir, d))]
    latest_run = max(runs, key=lambda d: os.path.getmtime(os.path.join(runs_dir, d)))
    
    return Path(runs_dir) / latest_run

@pytest.fixture
def mutation_fixture(valid_run_dir, tmp_path):
    mutated_dir = tmp_path / "mutated"
    hardlink_copytree(valid_run_dir, mutated_dir)
    return mutated_dir

def test_mutate_duplicate_canonical_product_id(mutation_fixture):
    fpath = mutation_fixture / "03_canonical_products.csv"

    with fpath.open("r", newline="", encoding="utf-8-sig") as src:
        reader = csv.DictReader(src)
        first_row = next(reader)
        second_row = next(reader)

    first_id = first_row["canonical_product_id"]
    second_id = second_row["canonical_product_id"]

    assert first_id
    assert second_id
    assert first_id != second_id

    # Buat duplikasi: ID baris pertama dipasang ke baris kedua.
    mutate_csv_cell_atomic(
        fpath,
        target_row_index=1,
        column_name="canonical_product_id",
        replacement=first_id,
    )

    proc = subprocess.run(
        ["python", VALIDATE_SCRIPT, str(mutation_fixture)],
        capture_output=True,
        text=True,
    )

    assert proc.returncode != 0, (
        "Validator gagal mendeteksi duplicate canonical_product_id.\n"
        f"stdout:\n{proc.stdout}\n"
        f"stderr:\n{proc.stderr}"
    )

def test_mutate_blank_merged_canonical_product_id(mutation_fixture):
    fpath = mutation_fixture / "product_fragment_linkage_review.csv"
    if fpath.exists():
        target_idx = 0
        with open(fpath, "r", newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for idx, row in enumerate(reader):
                if row.get("canonicalization_state") == "MERGED_TO_PARENT":
                    target_idx = idx
                    break
                    
        mutate_csv_cell_atomic(fpath, target_row_index=target_idx, column_name="canonical_product_id", replacement="")
            
    proc = subprocess.run(["python", VALIDATE_SCRIPT, str(mutation_fixture)], capture_output=True, text=True)
    assert proc.returncode != 0

def test_mutate_wrong_merged_canonical_product_id(mutation_fixture):
    fpath = mutation_fixture / "product_fragment_linkage_review.csv"
    if fpath.exists():
        target_idx = 0
        with open(fpath, "r", newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for idx, row in enumerate(reader):
                if row.get("canonicalization_state") == "MERGED_TO_PARENT":
                    target_idx = idx
                    break
        mutate_csv_cell_atomic(fpath, target_row_index=target_idx, column_name="canonical_product_id", replacement="wrong-id-12345")
            
    proc = subprocess.run(["python", VALIDATE_SCRIPT, str(mutation_fixture)], capture_output=True, text=True)
    assert proc.returncode != 0

def test_mutate_blank_wtcid_canonical_evidence(mutation_fixture):
    fpath = mutation_fixture / "03_canonical_products.csv"
    if fpath.exists():
        target_idx = 0
        with open(fpath, "r", newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for idx, row in enumerate(reader):
                if row.get("platform") == "WATSONS":
                    target_idx = idx
                    break
                    
        mutate_csv_cell_atomic(fpath, target_row_index=target_idx, column_name="canonicalization_evidence", replacement="")
            
    proc = subprocess.run(["python", VALIDATE_SCRIPT, str(mutation_fixture)], capture_output=True, text=True)
    assert proc.returncode != 0

def test_mutate_populate_parent_fields_on_canonical_product(mutation_fixture):
    fpath = mutation_fixture / "03_canonicalization_audit.csv"
    if fpath.exists():
        target_idx = 0
        with open(fpath, "r", newline="", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for idx, row in enumerate(reader):
                if row.get("canonicalization_state") == "CANONICAL_PRODUCT":
                    target_idx = idx
                    break
                    
        mutate_csv_cell_atomic(fpath, target_row_index=target_idx, column_name="parent_record_id", replacement="fake_parent")
            
    proc = subprocess.run(["python", VALIDATE_SCRIPT, str(mutation_fixture)], capture_output=True, text=True)
    assert proc.returncode != 0

def test_mutate_replace_promo_count(mutation_fixture):
    fpath = mutation_fixture / "pipeline_run_summary.json"
    if fpath.exists():
        with open(fpath, "r") as f:
            data = json.load(f)
        
        orig_promo = data.get("promo_mechanism_ready_count")
        orig_discount = data.get("discount_ready_count", 0)
        assert orig_promo != orig_discount, "Values are identical, cannot mutate effectively"
        
        data["promo_mechanism_ready_count"] = orig_discount
            
        with open(fpath, "w") as f:
            json.dump(data, f)
            
    proc = subprocess.run(["python", VALIDATE_SCRIPT, str(mutation_fixture)], capture_output=True, text=True)
    assert proc.returncode != 0

def test_mutate_blank_canonicalization_states(mutation_fixture):
    fpath = mutation_fixture / "pipeline_run_summary.json"
    if fpath.exists():
        with open(fpath, "r") as f:
            data = json.load(f)
        
        assert data.get("canonicalization_states_by_platform"), "Already empty"
        data["canonicalization_states_by_platform"] = {}
            
        with open(fpath, "w") as f:
            json.dump(data, f)
            
    proc = subprocess.run(["python", VALIDATE_SCRIPT, str(mutation_fixture)], capture_output=True, text=True)
    assert proc.returncode != 0

def test_mutate_duration_seconds(mutation_fixture):
    fpath = mutation_fixture / "pipeline_run_summary.json"
    if fpath.exists():
        with open(fpath, "r") as f:
            data = json.load(f)
        
        data["duration_seconds"] = 1
            
        with open(fpath, "w") as f:
            json.dump(data, f)
            
    proc = subprocess.run(["python", VALIDATE_SCRIPT, str(mutation_fixture)], capture_output=True, text=True)
    assert proc.returncode != 0

def test_mutate_remove_required_checks(mutation_fixture):
    fpath = mutation_fixture / "data_quality_report.csv"
    if fpath.exists():
        temp_path = fpath.with_suffix(fpath.suffix + ".tmp")
        with fpath.open("r", newline="", encoding="utf-8-sig") as src, \
             temp_path.open("w", newline="", encoding="utf-8") as dst:
            lines = src.readlines()
            dst.writelines([lines[0]] + lines[2:])
        os.replace(temp_path, fpath)
            
    proc = subprocess.run(["python", VALIDATE_SCRIPT, str(mutation_fixture)], capture_output=True, text=True)
    assert proc.returncode != 0
