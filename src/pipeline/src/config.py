import os
from pathlib import Path
from pydantic import BaseModel, Field

PROJECT_ROOT = Path(__file__).parent.parent

class Config(BaseModel):
    data_raw_dir: Path = PROJECT_ROOT / "data" / "raw"
    data_dir: Path = PROJECT_ROOT / "data"
    reference_dir: Path = PROJECT_ROOT / "data" / "reference"
    output_dir: Path = PROJECT_ROOT / "output"
    runs_dir: Path = PROJECT_ROOT / "output" / "runs"
    
    # Input files
    beautyhaul_path: Path = data_dir / "beautyhaul_dataset.csv"
    dandanku_path: Path = data_dir / "dandanku_dataset.csv"
    guardian_path: Path = data_dir / "guardian_dataset.csv"
    sociolla_path: Path = data_dir / "sociolla_dataset.csv"
    watsons_path: Path = data_dir / "watson_dataset.csv"
    
    # Reference files
    brand_aliases_path: Path = reference_dir / "brand_aliases.csv"
    category_mapping_path: Path = reference_dir / "category_mapping.csv"
    enrichment_overrides_path: Path = reference_dir / "enrichment_overrides.csv"
    
    # Run options
    enable_web_enrichment: bool = False
    allow_partial_sources: bool = False
    
    # Logs and Cache
    log_dir: Path = PROJECT_ROOT / "logs"
    tests_log_dir: Path = PROJECT_ROOT / "logs" / "tests"
    pipeline_log_dir: Path = PROJECT_ROOT / "logs" / "pipeline"
    web_cache_dir: Path = PROJECT_ROOT / "cache" / "web_enrichment"

config = Config()

# Ensure directories exist
config.output_dir.mkdir(parents=True, exist_ok=True)
config.reference_dir.mkdir(parents=True, exist_ok=True)
config.tests_log_dir.mkdir(parents=True, exist_ok=True)
config.pipeline_log_dir.mkdir(parents=True, exist_ok=True)
config.web_cache_dir.mkdir(parents=True, exist_ok=True)

