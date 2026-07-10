import sys
import argparse
import logging
from src.pipeline import run
from src.profiling import run_profiling
from src.config import config
from src.io_utils import logger

pipeline_logger = logging.getLogger("pipeline")

def main():
    parser = argparse.ArgumentParser(description="Run the Automated Competitive Analysis Pipeline")
    parser.add_argument("--enable-web-enrichment", action="store_true", help="Enable external web enrichment")
    parser.add_argument("--disable-web-enrichment", action="store_true", help="Disable external web enrichment (default)")
    parser.add_argument("--profile-only", action="store_true", help="Run profiling only")
    parser.add_argument("--allow-partial-sources", action="store_true", help="Continue pipeline if a source fails (development only)")
    
    args = parser.parse_args()
    
    if args.enable_web_enrichment and not args.disable_web_enrichment:
        config.enable_web_enrichment = True
        logger.info("Web enrichment enabled.")
    elif args.disable_web_enrichment:
        config.enable_web_enrichment = False
        logger.info("Web enrichment disabled.")
        
    if args.allow_partial_sources:
        config.allow_partial_sources = True
        logger.warning("Partial sources enabled. The pipeline will not fail on missing sources.")
    
    if args.profile_only:
        run_profiling()
        return
        
    logger.info("Running Data Harmonization Pipeline...")
    run_profiling()
    try:
        run_id, dq_report = run()
        print("\n" + "="*50)
        print("PIPELINE RUN COMPLETE")
        print("="*50)
        print(f"pipeline_run_id = {run_id}")
        for item in dq_report:
            status = item.get('status', 'UNKNOWN')
            check = item.get('check_name', 'UNKNOWN_CHECK')
            affected = item.get('affected_rows', 0)
            print(f"[{status}] {check}: {affected} affected")
        
        import shutil
        zip_name = f"output/runs/{run_id}"
        shutil.make_archive(zip_name, 'zip', zip_name)
        print(f"Packaged final release: {zip_name}.zip")
        print("="*50 + "\n")
    except Exception:
        pipeline_logger.exception("Pipeline execution failed")
        raise SystemExit(1)

if __name__ == "__main__":
    main()
