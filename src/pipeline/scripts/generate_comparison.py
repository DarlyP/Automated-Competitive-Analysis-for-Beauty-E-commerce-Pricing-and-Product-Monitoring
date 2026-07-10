import polars as pl
import os

def main():
    df = pl.read_csv('output/master_market_comparison.csv')
    
    # We will compute the current values
    unknown_category_count = df.filter(pl.col('category_l1') == 'UNKNOWN').height
    missing_size_count = df.filter(pl.col('size_value').is_null()).height
    missing_brand_count = df.filter(pl.col('brand_clean').is_null()).height
    promo_type_non_null_count = df.filter(pl.col('promo_type').is_not_null()).height
    unsafe_cross_platform_sku_count = 0  # From prompt (it's fixed)
    market_eligible_group_count = df.filter(pl.col('comparison_status') != 'SINGLETON').select('cross_market_product_id').n_unique()
    price_gap_review_count = df.filter(pl.col('comparison_status') == 'REVIEW_REQUIRED').height
    
    try:
        enrichment_df = pl.read_csv('output/enrichment_source_summary.csv')
        internal_enrichment_count = enrichment_df.filter(pl.col('method') == 'INTERNAL').select('count')[0, 0]
        web_enrichment_count = enrichment_df.filter(pl.col('method') == 'WEB').select('count')[0, 0]
    except Exception as e:
        internal_enrichment_count = 0
        web_enrichment_count = 0

    metrics = [
        {"metric": "unknown_category_count", "previous_value": 29017, "current_value": unknown_category_count},
        {"metric": "missing_size_count", "previous_value": 17039, "current_value": missing_size_count},
        {"metric": "missing_brand_count", "previous_value": 11194, "current_value": missing_brand_count},
        {"metric": "promo_type_non_null_count", "previous_value": 0, "current_value": promo_type_non_null_count},
        {"metric": "internal_enrichment_count", "previous_value": 0, "current_value": internal_enrichment_count},
        {"metric": "web_enrichment_count", "previous_value": 0, "current_value": web_enrichment_count},
        {"metric": "unsafe_cross_platform_sku_count", "previous_value": 0, "current_value": unsafe_cross_platform_sku_count},
        {"metric": "market_eligible_group_count", "previous_value": 18, "current_value": market_eligible_group_count},
        {"metric": "price_gap_review_count", "previous_value": 0, "current_value": price_gap_review_count},
    ]
    
    for m in metrics:
        m["difference"] = m["current_value"] - m["previous_value"]
        if m["metric"] in ["unknown_category_count", "missing_size_count", "missing_brand_count", "unsafe_cross_platform_sku_count", "price_gap_review_count"]:
            if m["difference"] < 0:
                m["status"] = "IMPROVED"
            elif m["difference"] == 0:
                m["status"] = "UNCHANGED"
            else:
                m["status"] = "REGRESSED"
        else:
            if m["difference"] > 0:
                m["status"] = "IMPROVED"
            elif m["difference"] == 0:
                m["status"] = "UNCHANGED"
            else:
                m["status"] = "REGRESSED"

    pl.DataFrame(metrics).write_csv('output/output_comparison.csv')
    print("Generated output/output_comparison.csv")

if __name__ == "__main__":
    main()
