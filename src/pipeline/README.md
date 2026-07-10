# Automated Competitive Analysis Pipeline

This repository contains a modular Python pipeline for cleaning, harmonizing, enriching, and orchestrating retail pricing data across five beauty e-commerce platforms (Beautyhaul, DAN+DAN, Guardian, Sociolla, and Watsons).

## Installation
Ensure you have Python 3.11+.
```bash
pip install -r requirements.txt
```

## Running the Pipeline
To run the full end-to-end process:
```bash
python run_pipeline.py
```

To run with web enrichment (Note: requires valid connections and implementations in `src/enrichment`):
```bash
python run_pipeline.py --enable-web-enrichment
```

To run profiling only:
```bash
python run_pipeline.py --profile-only
```

## Running Tests
```bash
pytest tests/
```

## Assumptions and Limitations
- Data scaling relies heavily on Polars LazyFrames. Watsons is processed lazily with batch functions for JSON extracting.
- True cross-platform product matching requires manual overrides or complex ML models, but currently uses a deterministic hash fallback for matching records that are exactly the same across brand, core name, and size.
- Some platforms contain anomalous "sale prices" which are larger than normal prices. These are handled gracefully and quarantined.
- Missing values such as `province` and `city` are currently intentionally mapped to null but kept in the schema as per requirement.
