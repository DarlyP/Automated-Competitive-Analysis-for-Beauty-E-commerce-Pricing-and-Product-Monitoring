import polars as pl
from pathlib import Path
import logging
from logging.handlers import RotatingFileHandler
from src.config import config

import sys
import uuid
from datetime import datetime, timezone

def setup_logger(name="pipeline", run_id=None):
    logger = logging.getLogger(name)
    
    # Remove existing handlers to isolate logs
    if logger.handlers:
        for handler in logger.handlers[:]:
            logger.removeHandler(handler)
            
    logger.setLevel(logging.INFO)
    
    # Console handler
    console_handler = logging.StreamHandler()
    console_formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)
    
    # File handler
    is_pytest = "pytest" in sys.modules or any("pytest" in arg for arg in sys.argv)
    
    if is_pytest:
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        log_file = config.tests_log_dir / f"pytest_{timestamp}.log"
    else:
        if run_id:
            log_dir = config.runs_dir / run_id
        else:
            log_dir = config.output_dir.parent / "logs" / "pipeline"
        log_dir.mkdir(parents=True, exist_ok=True)
        log_name = "pipeline.log"
        log_file = log_dir / log_name
        
    file_handler = RotatingFileHandler(log_file, maxBytes=10*1024*1024, backupCount=5)
    file_formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    file_handler.setFormatter(file_formatter)
    logger.addHandler(file_handler)
        
    return logger

logger = setup_logger()


def scan_csv_safe(file_path: Path, add_source_observation_id: bool = False) -> pl.LazyFrame:
    """Safely scan a CSV file that might have a BOM and large strings, using polars lazy evaluation."""
    if not file_path.exists():
        logger.error(f"File not found: {file_path}")
        return pl.LazyFrame()
    
    # We use ignore_errors to handle any malformed rows, and infer_schema_length=10000 
    # to better catch types, while treating everything as strings where possible during early stages
    lf = pl.scan_csv(
        file_path,
        ignore_errors=True,
        infer_schema_length=10000,
        null_values=["", "NA", "null", "NaN", "nan", "None", "NULL"]
    )
    
    if add_source_observation_id:
        lf = pl.scan_csv(
            file_path,
            ignore_errors=True,
            infer_schema_length=10000,
            null_values=["", "NA", "null", "NaN", "nan", "None", "NULL"],
            row_index_name="source_row_number",
            row_index_offset=1
        )
        
        fname = file_path.name
        platform_name = fname.replace('_dataset.csv', '').upper()
        if platform_name == "WATSON":
            platform_name = "WATSONS"
        elif platform_name == "DANDANKU":
            platform_name = "DANDAN"
            
        lf = lf.with_columns([
            pl.lit(fname).alias("source_file"),
            pl.concat_str([pl.lit(platform_name), pl.col("source_row_number").cast(pl.Utf8)]).hash(12345).cast(pl.Utf8).alias("raw_record_hash")
        ]).with_columns([
            pl.concat_str([pl.col("source_file"), pl.col("source_row_number").cast(pl.Utf8), pl.col("raw_record_hash")]).hash(54321).cast(pl.Utf8).alias("source_observation_id")
        ])
    
    return lf.with_columns(
        pl.col(pl.Utf8).replace(["", "NA", "null", "NaN", "nan", "None", "NULL"], None)
    )

def write_parquet(df: pl.DataFrame | pl.LazyFrame, output_path: Path):
    if isinstance(df, pl.LazyFrame):
        df.sink_parquet(output_path)
    else:
        df.write_parquet(output_path)

def write_csv(df: pl.DataFrame | pl.LazyFrame, output_path: Path):
    if isinstance(df, pl.LazyFrame):
        df = df.collect(engine="streaming")
    
    df.write_csv(output_path)
