import os
import shutil
import tempfile
import subprocess
import pytest
import json
import csv
import hashlib
from pathlib import Path

def run_validator(target_dir):
    result = subprocess.run(["python", "validate_output.py", str(target_dir)], capture_output=True, text=True)
    return result.returncode

def update_manifest(dst: Path):
    manifest_path = dst / "manifest.json"
    with open(manifest_path, 'r') as f:
        manifest = json.load(f)
    
    for meta in manifest.get("files", []):
        fpath = dst / meta["file_name"]
        if fpath.exists():
            sz = fpath.stat().st_size
            hasher = hashlib.sha256()
            with open(fpath, 'rb') as fp:
                buf = fp.read(65536)
                while len(buf) > 0:
                    hasher.update(buf)
                    buf = fp.read(65536)
            meta["size_bytes"] = sz
            meta["sha256"] = hasher.hexdigest()
            
    # Writing opens with 'w', breaking the hardlink to the original file
    with open(manifest_path, 'w') as f:
        json.dump(manifest, f)

def hardlink_copytree(src: Path, dst: Path) -> None:
    def copy_function(source: str, destination: str) -> str:
        try:
            os.link(source, destination)
        except OSError:
            shutil.copy2(source, destination)
        return destination

    shutil.copytree(src, dst, copy_function=copy_function)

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
            raise AssertionError(f"No header in {path}")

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
            f"Could not mutate row {target_row_index} column {column_name} in {path}"
        )

    os.replace(temp_path, path)

@pytest.fixture(scope="session")
def base_run_dir():
    # If output/latest does not exist, tests will skip or fail.
    # Assumes run_pipeline.py has been run.
    assert os.path.exists("output/latest")
    return Path("output/latest").resolve()

@pytest.fixture
def mutation_fixture(base_run_dir, tmp_path):
    target = tmp_path / "latest"
    hardlink_copytree(base_run_dir, target)
    return target

def test_mutate_duplicate_canonical_product_id(mutation_fixture):
    # Find the second row's ID to duplicate into the first
    target_csv = mutation_fixture / "03_canonical_products.csv"
    with open(target_csv, "r", newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        next(reader) # skip first
        second_row = next(reader)
        dup_id = second_row["canonical_product_id"]
        
    mutate_csv_cell_atomic(target_csv, target_row_index=0, column_name="canonical_product_id", replacement=dup_id)
    update_manifest(mutation_fixture)
    assert run_validator(mutation_fixture) != 0

def test_mutate_blank_merged_canonical_product_id(mutation_fixture):
    target_csv = mutation_fixture / "product_fragment_linkage_review.csv"
    
    # We need to target a MERGED_TO_PARENT row. Let's find one.
    target_idx = 0
    with open(target_csv, "r", newline="", encoding="utf-8-sig") as f:
        for idx, row in enumerate(csv.DictReader(f)):
            if row.get("canonicalization_state") == "MERGED_TO_PARENT":
                target_idx = idx
                break
                
    mutate_csv_cell_atomic(target_csv, target_row_index=target_idx, column_name="canonical_product_id", replacement="")
    update_manifest(mutation_fixture)
    assert run_validator(mutation_fixture) != 0

def test_mutate_wrong_merged_canonical_product_id(mutation_fixture):
    target_csv = mutation_fixture / "product_fragment_linkage_review.csv"
    
    target_idx = 0
    with open(target_csv, "r", newline="", encoding="utf-8-sig") as f:
        for idx, row in enumerate(csv.DictReader(f)):
            if row.get("canonicalization_state") == "MERGED_TO_PARENT":
                target_idx = idx
                break
                
    mutate_csv_cell_atomic(target_csv, target_row_index=target_idx, column_name="canonical_product_id", replacement="WRONG-ID-123")
    update_manifest(mutation_fixture)
    assert run_validator(mutation_fixture) != 0

def test_mutate_blank_wtcid_canonical_evidence(mutation_fixture):
    target_csv = mutation_fixture / "watsons_wtcid_accounting.csv"
    
    target_idx = 0
    with open(target_csv, "r", newline="", encoding="utf-8-sig") as f:
        for idx, row in enumerate(csv.DictReader(f)):
            if row.get("evidence"):
                target_idx = idx
                break
                
    mutate_csv_cell_atomic(target_csv, target_row_index=target_idx, column_name="evidence", replacement="")
    update_manifest(mutation_fixture)
    assert run_validator(mutation_fixture) != 0

def test_mutate_canonical_wtcid_parent_field(mutation_fixture):
    target_csv = mutation_fixture / "watsons_wtcid_accounting.csv"
    
    target_idx = 0
    with open(target_csv, "r", newline="", encoding="utf-8-sig") as f:
        for idx, row in enumerate(csv.DictReader(f)):
            if row.get("final_state") == "CANONICAL_PRODUCT":
                target_idx = idx
                break
                
    mutate_csv_cell_atomic(target_csv, target_row_index=target_idx, column_name="parent_record_id", replacement="SOME_PARENT")
    update_manifest(mutation_fixture)
    assert run_validator(mutation_fixture) != 0

def test_mutate_replace_promo_count(mutation_fixture):
    fpath = mutation_fixture / "pipeline_run_summary.json"
    with open(fpath, "r") as f:
        summ = json.load(f)
    
    summ["promo_mechanism_ready_count"] = summ.get("discount_ready_count", 0)
    
    # Write breaks the hard link
    with open(fpath, "w") as f:
        json.dump(summ, f)
        
    assert run_validator(mutation_fixture) != 0

def test_mutate_blank_canonicalization_states(mutation_fixture):
    fpath = mutation_fixture / "pipeline_run_summary.json"
    with open(fpath, "r") as f:
        summ = json.load(f)
        
    assert bool(summ.get("canonicalization_states_by_platform")), "Fixture was already empty"
    summ["canonicalization_states_by_platform"] = {}
    
    with open(fpath, "w") as f:
        json.dump(summ, f)
        
    assert run_validator(mutation_fixture) != 0

def test_mutate_duration_seconds(mutation_fixture):
    fpath = mutation_fixture / "pipeline_run_summary.json"
    with open(fpath, "r") as f:
        summ = json.load(f)
        
    summ["duration_seconds"] = 1.0
    
    with open(fpath, "w") as f:
        json.dump(summ, f)
        
    assert run_validator(mutation_fixture) != 0

def test_mutate_manifest_hash(mutation_fixture):
    fpath = mutation_fixture / "manifest.json"
    with open(fpath, "r") as f:
        manifest = json.load(f)
        
    # Corrupt a hash
    if manifest.get("files"):
        manifest["files"][0]["sha256"] = "badhash"
        
    with open(fpath, "w") as f:
        json.dump(manifest, f)
        
    assert run_validator(mutation_fixture) != 0

def test_mutate_summary_match_review_count(mutation_fixture):
    fpath = mutation_fixture / "pipeline_run_summary.json"
    with open(fpath, "r") as f:
        summ = json.load(f)
        
    summ["match_review_count"] = summ.get("match_review_count", 0) + 100
    
    with open(fpath, "w") as f:
        json.dump(summ, f)
        
    assert run_validator(mutation_fixture) != 0

def test_mutate_summary_market_review_count(mutation_fixture):
    fpath = mutation_fixture / "pipeline_run_summary.json"
    with open(fpath, "r") as f:
        summ = json.load(f)
        
    summ["market_review_count"] = summ.get("market_review_count", 0) + 100
    
    with open(fpath, "w") as f:
        json.dump(summ, f)
        
    assert run_validator(mutation_fixture) != 0
