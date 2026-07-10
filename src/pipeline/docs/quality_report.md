# Data Quality Report

This report is generated dynamically by the pipeline. Please check the `output/data_quality_report.csv` and `output/quarantine_records.csv` for the detailed metrics from the latest run.

## Known Limitations
- Watsons prices are extracted from JSON blobs via regex which might fail for novel promo formats.
- Sociolla extreme discounts (>90%) are quarantined because they often represent placeholder prices rather than real market dynamics.
- Matching uses deterministic hashing. True fuzzy matching for cross-platform comparison is partially implemented and requires review.
