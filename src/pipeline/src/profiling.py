import polars as pl
from pathlib import Path
from src.io_utils import scan_csv_safe, logger
from src.config import config

def profile_dataset(file_path: Path, source_name: str) -> dict:
    logger.info(f"Profiling {source_name} dataset...")
    try:
        df = scan_csv_safe(file_path)
        
        # We need to compute stats but for Watsons we have to be careful with memory.
        # We can collect some basic stats by aggregating on the lazy frame, then collect.
        
        row_count_df = df.select(pl.len().alias("row_count")).collect()
        if row_count_df.height == 0 or row_count_df.item() == 0:
            return {"source": source_name, "row_count": 0}
            
        row_count = row_count_df.item()
        columns = df.collect_schema().names()
        
        return {
            "source": source_name,
            "row_count": row_count,
            "column_count": len(columns)
        }
    except Exception as e:
        logger.error(f"Error profiling {source_name}: {e}")
        return {"source": source_name, "error": str(e)}

def run_profiling():
    results = []
    
    datasets = [
        (config.beautyhaul_path, "Beautyhaul"),
        (config.dandanku_path, "Dandanku"),
        (config.guardian_path, "Guardian"),
        (config.sociolla_path, "Sociolla"),
        (config.watsons_path, "Watsons"),
    ]
    
    for path, name in datasets:
        stats = profile_dataset(path, name)
        results.append(stats)
        
    res_df = pl.DataFrame(results)
    res_df.write_csv(config.output_dir / "input_profile.csv")
    logger.info(f"Profiling complete. Output saved to {config.output_dir / 'input_profile.csv'}")
    
if __name__ == "__main__":
    run_profiling()
