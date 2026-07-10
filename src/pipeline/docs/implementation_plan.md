# Automated Competitive Analysis Pipeline Implementation Plan

This document outlines the architecture and steps to build a modular, memory-efficient, and reproducible Python pipeline using `polars` and `pyarrow`. The pipeline will clean, harmonize, enrich, and combine five retail datasets (`beautyhaul`, `dandanku`, `guardian`, `sociolla`, `watson`) into a single long-format CSV.

## Project Structure
We will set up the project exactly as specified:
```text
project/
├─ data/
│  ├─ raw/
│  └─ reference/
│     ├─ brand_aliases.csv
│     ├─ category_mapping.csv
│     └─ enrichment_overrides.csv
├─ output/
├─ src/
│  ├─ config.py
│  ├─ io_utils.py
│  ├─ profiling.py
│  ├─ text_normalization.py
│  ├─ size_parser.py
│  ├─ price_validation.py
│  ├─ taxonomy.py
│  ├─ enrichment/
│  │  ├─ policy.py
│  │  ├─ candidate_builder.py
│  │  ├─ cross_source_lookup.py
│  │  ├─ external_lookup.py
│  │  ├─ validators.py
│  │  └─ cache.py
│  ├─ cleaners/
│  │  ├─ beautyhaul.py
│  │  ├─ dandanku.py
│  │  ├─ guardian.py
│  │  ├─ sociolla.py
│  │  └─ watsons.py
│  ├─ harmonize.py
│  ├─ product_matching.py
│  ├─ market_metrics.py
│  ├─ validation.py
│  └─ pipeline.py
├─ tests/
│  ├─ test_price_validation.py
│  ├─ test_size_parser.py
│  ├─ test_watsons_parser.py
│  ├─ test_product_matching.py
│  └─ test_enrichment.py
├─ run_pipeline.py
├─ requirements.txt
├─ README.md
└─ docs/
   ├─ data_dictionary.md
   └─ quality_report.md
```

## Implementation Phases

### Phase 1: Input Profiling (`src/profiling.py`)
- We will use `polars.scan_csv` to lazily process the datasets. 
- A function `profile_dataset()` will compute row counts, null rates, data types, min/max prices, sale vs normal price anomalies, top repeated prices, etc.
- Output: `output/input_profile.csv`.

### Phase 2: Source Cleaners (`src/cleaners/`)
Each file gets a dedicated module that returns a standardized staging schema (saving an optional parquet file):
- **Beautyhaul**: Handle `is_flash_sale` logic, ignore `has_discount`, derive categories from path if available.
- **DAN+DAN**: Discard `is_promo=UNKNOWN`, set `availability="UNKNOWN"` where null.
- **Guardian**: Recompute discount and compare. Keep `category_path_all` as metadata.
- **Sociolla**: Add strict validation. If discount > 90% or price repeats heavily, quarantine price.
- **Watsons**: Parse `promo_raw_json`. Deduplicate listings based on product name + image path. Handle dual prices via text extraction. Avoid reading full HTML.

### Phase 3: Identity Standardization (`src/text_normalization.py`, `src/size_parser.py`)
- **Brand Normalization**: Use `data/reference/brand_aliases.csv`.
- **Name Normalization**: Remove promo tags from core name, but retain shade, size, flavor, etc.
- **Size Parsing**: Extract size, unit, pack count, and convert to standardized units (ml, g, etc.).

### Phase 4: Taxonomy (`src/taxonomy.py`)
- Standardized taxonomy mappings applied via `data/reference/category_mapping.csv`. Outputs unmatched to `output/unmapped_categories.csv`.

### Phase 5: Price & Promo Standardization (`src/price_validation.py`)
- Calculate `effective_price`, compute exact discounts, and apply strict IQR/MAD flagging. Add `price_analysis_eligible` logic for quarantine vs usable pricing.

### Phase 6: Location
- Hardcode national level columns and flag missing granular location data as per specification.

### Phase 7: Missing Data Enrichment (`src/enrichment/`)
- Tiered strategy: Self-row > Internal Dedupe > Cross-platform > Reference Files > Web (Optional).
- Generate candidates based on exact keys. Maintain strict audit trail in `output/enrichment_log.csv`.
- Support `--enable-web-enrichment` flag via CLI.

### Phase 8: Product Matching (`src/product_matching.py`)
- Create `product_family_id` and `cross_market_product_id` using blocking and `rapidfuzz`. 
- Categorize matches into EXACT, HIGH_CONFIDENCE, REVIEW, UNMATCHED.

### Phase 9: Temporal Comparability
- Flag snapshot gaps (STRICT, ACCEPTABLE, WEAK, NOT_COMPARABLE).

### Phase 10 & 11: Eligibility & Market Metrics (`src/harmonize.py`, `src/market_metrics.py`)
- Calculate metrics (market min/max, indices, ranks) only on valid `market_comparison_eligible` records.

### Testing (`tests/`)
- Complete `pytest` suite covering specific parsing edge cases (Watsons, sizes, price comparisons).

## Open Questions
- Is there any specific external APIs/endpoints expected for the web enrichment, or should I use generalized search engines (which might be blocked)? I plan to use standard request to known domains if possible, or just build the framework for it without hitting actual APIs for now to keep it completely independent.
- Are there any predefined brand aliases or category mappings you want me to pre-fill in the reference CSVs?
