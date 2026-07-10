# Data Dictionary: Master Market Comparison

This file defines the columns in the `output/master_market_comparison.csv` dataset.

| Column Name | Type | Description |
| ----------- | ---- | ----------- |
| `record_id` | String | Unique identifier for the row, deterministically generated from platform and source_product_id. |
| `platform` | String | The source platform (`BEAUTYHAUL`, `DANDAN`, `GUARDIAN`, `SOCIOLLA`, `WATSONS`). |
| `source_product_id` | String | Original ID from the source. Generated via hash for Watsons. |
| `sku` | String | SKU from the source, if available. |
| `product_family_id` | String | ID grouping the same core product regardless of variant/shade. |
| `cross_market_product_id` | String | ID grouping the exact same product and variant across platforms. |
| `match_status` | String | EXACT, HIGH_CONFIDENCE, REVIEW, or UNMATCHED. |
| `match_score` | Float | Confidence score of the match. |
| `match_method` | String | How the match was determined. |
| `product_name_raw` | String | Raw name from source. |
| `product_name_clean` | String | Cleaned name without promo tags. |
| `product_core_name` | String | Cleaned name without brand and promo tags. |
| `brand_raw` | String | Raw brand name from source. |
| `brand_clean` | String | Normalized brand name using reference mapping. |
| `category_raw` | String | Raw category string or path. |
| `category_l1` | String | Level 1 Taxonomy (e.g. SKINCARE). |
| `category_l2` | String | Level 2 Taxonomy. |
| `category_l3` | String | Level 3 Taxonomy. |
| `variant_name_clean` | String | The shade/variant if available. |
| `size_text_raw` | String | The raw string denoting size. |
| `size_value` | Float | Numeric size. |
| `size_unit` | String | Standardized unit (ml, g, pcs, etc.). |
| `pack_count` | Integer | Pack multiple. |
| `total_content_value` | Float | size_value * pack_count. |
| `total_content_unit` | String | Unit of total content. |
| `product_url` | String | URL to the product. |
| `image_url` | String | URL to the main image. |
| `currency` | String | IDR. |
| `normal_price_raw` | Float | Raw normal price. |
| `sale_price_raw` | Float | Raw sale price. |
| `effective_price_min` | Float | The lowest effective price a consumer pays. |
| `discount_amount` | Float | Normal - Sale. |
| `discount_percent_computed` | Float | Computed discount %. |
| `price_basis` | String | SINGLE_PRICE or VARIANT_RANGE. |
| `is_promo` | Boolean | True if there's a valid sale. |
| `availability` | String | e.g. IN_STOCK, OUT_OF_STOCK, UNKNOWN. |
| `scraped_at_utc` | String | ISO timestamp of data capture. |
| `snapshot_date` | String | YYYY-MM-DD of capture. |
| `snapshot_gap_days` | Float | Days between earliest and latest capture for this cross_market product. |
| `temporal_comparison_tier` | String | STRICT, ACCEPTABLE, WEAK, NOT_COMPARABLE. |
| `price_analysis_eligible` | Boolean | True if price is usable. |
| `market_comparison_eligible` | Boolean | True if it can be compared to others. |
| `market_median_price` | Float | Median effective price across platforms. |
| `price_rank` | Integer | Rank of price (1 is cheapest). |
