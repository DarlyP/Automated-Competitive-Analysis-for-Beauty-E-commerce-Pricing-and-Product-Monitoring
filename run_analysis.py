"""
==========================================================================
Beauty E-commerce Competitive Analysis — Full Implementation
==========================================================================
Implements all 8 analyses from the analytical framework:
  1. Pricing & Promotional Strategy Effectiveness
  2. Cross-Platform Price Parity & Channel Strategy
  3. Advertising Creative & Engagement ROI
  4. Trend Forecasting vs. Market Saturation
  5. Brand Health & Customer Satisfaction
  6. Ad Campaign Lifecycle & Fatigue
  7. Macro-Economic Impact on Beauty Spend
  8. Digital Payment Infrastructure & Market Readiness

Outputs:
  - Per-analysis CSV files in Analysis_Data/analysis_output/
  - Consolidated analysis_report.md with key findings
==========================================================================
"""

import os
import sys
import re
import warnings
import json
from datetime import datetime
from pathlib import Path

# Fix Windows console encoding for Unicode characters
if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.feature_extraction.text import TfidfVectorizer

warnings.filterwarnings("ignore")

# ──────────────────────────────────────────────────────────────────────────
# CONFIGURATION
# ──────────────────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data" / "external"
PIPELINE_DATA = BASE_DIR / "src" / "pipeline" / "data"
OUTPUT_DIR = BASE_DIR / "assets" / "analysis_output"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

REPORT_LINES = []  # accumulate markdown lines for final report


def section(title: str):
    """Add a section header to the report."""
    REPORT_LINES.append(f"\n---\n\n## {title}\n")


def text(content: str):
    """Add freeform text to the report."""
    REPORT_LINES.append(content)


def table(df: pd.DataFrame, max_rows: int = 30):
    """Add a DataFrame as a markdown table to the report."""
    REPORT_LINES.append(df.head(max_rows).to_markdown(index=False))
    REPORT_LINES.append("")


def save_csv(df: pd.DataFrame, name: str):
    """Save a DataFrame to the output directory."""
    path = OUTPUT_DIR / name
    df.to_csv(path, index=False, encoding="utf-8-sig")
    print(f"  ✓ Saved {path.name}  ({len(df)} rows)")
    return path


# ──────────────────────────────────────────────────────────────────────────
# DATA LOADING
# ──────────────────────────────────────────────────────────────────────────
print("=" * 70)
print("LOADING DATASETS")
print("=" * 70)

# --- Skincare product data ---
print("\n[1/5] Loading Skincare product data...")
skincare = pd.read_csv(
    PIPELINE_DATA / "04_analysis_ready.csv",
    low_memory=False,
)
# Parse numerics
for col in [
    "normal_price_raw", "sale_price_raw", "effective_price_min",
    "effective_price_max", "discount_amount", "discount_percent_computed",
    "discount_percent_source", "market_min_price", "market_max_price",
    "market_median_price", "price_gap_to_market_min",
    "price_index_vs_market_median", "rating", "review_count",
    "size_value", "match_score", "record_quality_score",
]:
    skincare[col] = pd.to_numeric(skincare[col], errors="coerce")
# Parse booleans
for col in [
    "is_discounted", "is_preorder", "is_official_store",
    "is_tier_1_brand", "is_mass_market", "eligible_for_pricing_analysis",
    "eligible_for_positioning_analysis"
]:
    skincare[col] = skincare[col] == True

print(f"  → Skincare: {len(skincare)} rows")

# --- Facebook Ads ---
print("\n[2/5] Loading Facebook Ads data...")
ads = pd.read_csv(
    DATA_DIR / "Facebook" / "output" / "final_merged_cleaned_ads.csv",
    low_memory=False,
)
print(f"  → Ads: {len(ads)} rows")

# --- Google Trends ---
print("\n[3/5] Loading Google Trends data...")
gt_dir = DATA_DIR / "Google Trends" / "Output_English"
gt_ts = pd.read_csv(gt_dir / "all_time_series_data.csv")
gt_ts["Date"] = pd.to_datetime(gt_ts["Date"], errors="coerce")
gt_ts["Search Interest"] = pd.to_numeric(gt_ts["Search Interest"], errors="coerce")
gt_rising = pd.read_csv(gt_dir / "all_rising_searches_data.csv")
gt_top = pd.read_csv(gt_dir / "all_top_searches_data.csv")
print(f"  → Time series: {len(gt_ts):,} | Rising: {len(gt_rising):,} | Top: {len(gt_top):,}")

# --- Bank Indonesia ---
print("\n[4/5] Loading Bank Indonesia data...")
bi_ecom = pd.read_csv(DATA_DIR / "Bank Indonesia" / "Ecommerce_Historical_EN.csv")
bi_qris = pd.read_csv(DATA_DIR / "Bank Indonesia" / "QRIS_Historical_EN.csv")
bi_emoney = pd.read_csv(DATA_DIR / "Bank Indonesia" / "Electronic_Money_Historical_EN.csv")
bi_dbank = pd.read_csv(DATA_DIR / "Bank Indonesia" / "Digital_Banking_Transactions_2019_2024_EN.csv")
bi_payment = pd.read_csv(DATA_DIR / "Bank Indonesia" / "Payment_System_Statistics_Summary_EN.csv")
print(f"  → Ecom: {len(bi_ecom)} | QRIS: {len(bi_qris)} | E-Money: {len(bi_emoney)} | DBank: {len(bi_dbank)} | Payment: {len(bi_payment)}")

# --- BPS ---
print("\n[5/5] Loading BPS data...")
bps_ecom = pd.read_csv(DATA_DIR / "BPS" / "English" / "bps_ecommerce_statistics_2024.csv")
bps_gdp = pd.read_csv(
    DATA_DIR / "BPS" / "English" / "BPS_GRDP_Per_Capita_EN.csv"
)
bps_pop = pd.read_csv(
    DATA_DIR / "BPS" / "English" / "BPS_Population_2025_EN.csv"
)
bps_internet = pd.read_csv(
    DATA_DIR / "BPS" / "English" / "BPS_Internet_Penetration_EN.csv",
    skiprows=3,
)
# Fix BPS internet columns
if bps_internet.shape[1] >= 4:
    bps_internet.columns = ["Province", "Urban", "Rural", "Urban_Rural"][:bps_internet.shape[1]]
    for c in ["Urban", "Rural", "Urban_Rural"]:
        if c in bps_internet.columns:
            bps_internet[c] = pd.to_numeric(bps_internet[c], errors="coerce")
    bps_internet = bps_internet.dropna(subset=["Province"])

# BPS expenditure
bps_exp = pd.read_csv(
    DATA_DIR / "BPS" / "English" / "BPS_Expenditure_EN.csv",
    skiprows=3,
    header=None,
)
print(f"  → BPS files loaded")

print("\n" + "=" * 70)
print("ALL DATA LOADED SUCCESSFULLY")
print("=" * 70)


# ======================================================================
# REPORT HEADER
# ======================================================================
REPORT_LINES.append("# Beauty E-commerce Competitive Analysis Report")
REPORT_LINES.append(f"\n**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M')}")
REPORT_LINES.append(f"\n**Data Sources:** Skincare Products ({len(skincare):,} records), "
                     f"Facebook Ads ({len(ads):,} records), "
                     f"Google Trends ({len(gt_ts):,} time-series points), "
                     f"Bank Indonesia (5 datasets), BPS (6 datasets)\n")


# ======================================================================
# ANALYSIS 1 — Pricing & Promotional Strategy Effectiveness
# ======================================================================
print("\n" + "=" * 70)
print("ANALYSIS 1 — Pricing & Promotional Strategy Effectiveness")
print("=" * 70)
section("Analysis 1 — Pricing & Promotional Strategy Effectiveness")

# M1.1 — Average Discount Depth per Brand
promo_eligible = skincare[
    (skincare["price_analysis_eligible"] == True) &
    (skincare["is_promo"] == True) &
    (skincare["discount_percent_computed"].notna()) &
    (skincare["discount_percent_computed"] > 0)
].copy()

brand_discount = promo_eligible.groupby("brand_clean").agg(
    avg_discount_pct=("discount_percent_computed", "mean"),
    median_discount_pct=("discount_percent_computed", "median"),
    std_discount_pct=("discount_percent_computed", "std"),
    min_discount_pct=("discount_percent_computed", "min"),
    max_discount_pct=("discount_percent_computed", "max"),
    sku_count=("record_id", "nunique"),
).reset_index()
brand_discount = brand_discount.sort_values("avg_discount_pct", ascending=False)
brand_discount = brand_discount.round(2)
save_csv(brand_discount, "A1_brand_discount_depth.csv")

text("\n### M1.1 — Average Discount Depth per Brand (Top 20)")
text("*Brands with the deepest average discounts — higher values indicate aggressive price-cutting strategies.*\n")
table(brand_discount.head(20))

# M1.2 — Promo Participation Rate per Brand
price_eligible = skincare[skincare["price_analysis_eligible"] == True].copy()
brand_promo_rate = price_eligible.groupby("brand_clean").agg(
    total_skus=("record_id", "nunique"),
    promo_skus=("is_promo", lambda x: x.sum()),
).reset_index()
brand_promo_rate["promo_participation_rate"] = (
    brand_promo_rate["promo_skus"] / brand_promo_rate["total_skus"] * 100
).round(2)
brand_promo_rate = brand_promo_rate.sort_values("promo_participation_rate", ascending=False)
save_csv(brand_promo_rate, "A1_brand_promo_participation.csv")

text("\n### M1.2 — Promo Participation Rate (Top 20)")
text("*Percentage of each brand's eligible catalog currently on promotion.*\n")
table(brand_promo_rate.head(20))

# M1.3 — Promo Mechanic Distribution
promo_type_dist = promo_eligible.groupby(["brand_clean", "promo_type"]).size().reset_index(name="count")
promo_type_summary = promo_eligible.groupby("promo_type").agg(
    total_records=("record_id", "count"),
    unique_brands=("brand_clean", "nunique"),
    avg_discount=("discount_percent_computed", "mean"),
).reset_index().round(2)
promo_type_summary = promo_type_summary.sort_values("total_records", ascending=False)
save_csv(promo_type_dist, "A1_promo_type_by_brand.csv")
save_csv(promo_type_summary, "A1_promo_type_summary.csv")

text("\n### M1.3 — Promo Mechanic Distribution (Overall)")
text("*Which promotional mechanics are most commonly used across the market.*\n")
table(promo_type_summary)

# Summary stats
text(f"\n### Key Findings — Analysis 1")
text(f"- **Total brands with active promotions:** {brand_discount['brand_clean'].nunique()}")
text(f"- **Market-wide average discount depth:** {promo_eligible['discount_percent_computed'].mean():.1f}%")
text(f"- **Market-wide median discount depth:** {promo_eligible['discount_percent_computed'].median():.1f}%")
text(f"- **Most aggressive brand:** {brand_discount.iloc[0]['brand_clean']} at {brand_discount.iloc[0]['avg_discount_pct']:.1f}% average discount")
if len(promo_type_summary) > 0:
    text(f"- **Most common promo type:** {promo_type_summary.iloc[0]['promo_type']} ({promo_type_summary.iloc[0]['total_records']} records)")
text("")

print("  ✓ Analysis 1 complete")


# ======================================================================
# ANALYSIS 2 — Cross-Platform Price Parity & Channel Strategy
# ======================================================================
print("\n" + "=" * 70)
print("ANALYSIS 2 — Cross-Platform Price Parity & Channel Strategy")
print("=" * 70)
section("Analysis 2 — Cross-Platform Price Parity & Channel Strategy")

# M2.1 — Price Dispersion Index (CV) per product across platforms
mkt_eligible = skincare[
    (skincare["market_comparison_eligible"] == True) &
    (skincare["effective_price_min"].notna()) &
    (skincare["effective_price_min"] > 0)
].copy()

if len(mkt_eligible) > 0:
    product_price_cv = mkt_eligible.groupby("cross_market_product_id").agg(
        mean_price=("effective_price_min", "mean"),
        std_price=("effective_price_min", "std"),
        min_price=("effective_price_min", "min"),
        max_price=("effective_price_min", "max"),
        platform_count=("platform", "nunique"),
        platforms=("platform", lambda x: " | ".join(sorted(x.unique()))),
    ).reset_index()
    product_price_cv["cv_percent"] = (
        (product_price_cv["std_price"] / product_price_cv["mean_price"]) * 100
    ).round(2)
    product_price_cv = product_price_cv[product_price_cv["platform_count"] > 1].sort_values(
        "cv_percent", ascending=False
    )
    save_csv(product_price_cv, "A2_product_price_dispersion.csv")
    text("\n### M2.1 — Products with Highest Price Dispersion Across Platforms (Top 20)")
    text("*CV% > 15% indicates severe channel conflict.*\n")
    table(product_price_cv.head(20))
else:
    text("\n> [!NOTE]\n> Insufficient multi-platform data for cross-platform price parity analysis.\n")

# M2.2 — Platform Cheapest Win Rate
mkt_ready = skincare[
    (skincare["market_comparison_ready"] == True) &
    (skincare["is_market_cheapest"].notna())
].copy()

if len(mkt_ready) > 0:
    platform_wins = mkt_ready.groupby("platform").agg(
        total_comparisons=("record_id", "count"),
        cheapest_wins=("is_market_cheapest", "sum"),
    ).reset_index()
    platform_wins["win_rate_pct"] = (
        platform_wins["cheapest_wins"] / platform_wins["total_comparisons"] * 100
    ).round(2)
    platform_wins = platform_wins.sort_values("win_rate_pct", ascending=False)
    save_csv(platform_wins, "A2_platform_cheapest_wins.csv")
    text("\n### M2.2 — Platform Cheapest Win Rate")
    text("*Which platform most frequently offers the lowest price.*\n")
    table(platform_wins)
else:
    text("\n> [!NOTE]\n> No market-comparison-ready records available for platform win rate analysis.\n")

# M2.3 — Price Gap Distribution by Platform
if "price_gap_to_market_min" in skincare.columns:
    gap_data = skincare[
        (skincare["price_gap_to_market_min"].notna()) &
        (skincare["price_gap_to_market_min"] > 0)
    ].copy()
    if len(gap_data) > 0:
        platform_gap = gap_data.groupby("platform").agg(
            mean_gap_idr=("price_gap_to_market_min", "mean"),
            median_gap_idr=("price_gap_to_market_min", "median"),
            p25_gap=("price_gap_to_market_min", lambda x: x.quantile(0.25)),
            p75_gap=("price_gap_to_market_min", lambda x: x.quantile(0.75)),
            max_gap=("price_gap_to_market_min", "max"),
            record_count=("record_id", "count"),
        ).reset_index().round(0)
        platform_gap = platform_gap.sort_values("median_gap_idr", ascending=False)
        save_csv(platform_gap, "A2_platform_price_gap.csv")
        text("\n### M2.3 — Price Gap to Market Minimum by Platform")
        text("*How much each platform charges above the cheapest available price (IDR).*\n")
        table(platform_gap)

text(f"\n### Key Findings — Analysis 2")
text(f"- **Total products in dataset:** {skincare['cross_market_product_id'].nunique():,}")
text(f"- **Platforms represented:** {', '.join(skincare['platform'].dropna().unique())}")
multi_platform = skincare.groupby("cross_market_product_id")["platform"].nunique()
text(f"- **Products on 2+ platforms:** {(multi_platform > 1).sum():,}")
text("")

print("  ✓ Analysis 2 complete")


# ======================================================================
# ANALYSIS 3 — Advertising Creative & Engagement ROI
# ======================================================================
print("\n" + "=" * 70)
print("ANALYSIS 3 — Advertising Creative & Engagement ROI")
print("=" * 70)
section("Analysis 3 — Advertising Creative & Engagement ROI")

# Clean ads data for engagement analysis
ads_eng = ads.copy()
ads_eng["total_engagement"] = ads_eng[["likes", "comments", "shares"]].sum(axis=1)
ads_eng["has_engagement"] = ads_eng["total_engagement"] > 0

# M3.1 — Engagement Rate per Ad (where views > 0)
ads_with_views = ads_eng[ads_eng["views"].notna() & (ads_eng["views"] > 0)].copy()
if len(ads_with_views) > 0:
    ads_with_views["engagement_rate"] = (
        ads_with_views["total_engagement"] / ads_with_views["views"]
    )
    eng_by_store = ads_with_views.groupby("store_name").agg(
        ad_count=("ad_id", "nunique"),
        mean_engagement_rate=("engagement_rate", "mean"),
        median_engagement_rate=("engagement_rate", "median"),
        total_likes=("likes", "sum"),
        total_comments=("comments", "sum"),
        total_shares=("shares", "sum"),
        total_views=("views", "sum"),
    ).reset_index().round(4)
    eng_by_store = eng_by_store.sort_values("median_engagement_rate", ascending=False)
    save_csv(eng_by_store, "A3_engagement_by_store.csv")
    text("\n### M3.1 — Engagement Rate by Advertiser (Top 20)")
    text("*Engagement rate = (likes + comments + shares) / views*\n")
    table(eng_by_store.head(20))

# Engagement by media type
eng_by_media = ads_eng.groupby("media_type").agg(
    ad_count=("ad_id", "nunique"),
    mean_likes=("likes", "mean"),
    mean_comments=("comments", "mean"),
    mean_shares=("shares", "mean"),
    mean_engagement=("total_engagement", "mean"),
).reset_index().round(2)
eng_by_media = eng_by_media.sort_values("mean_engagement", ascending=False)
save_csv(eng_by_media, "A3_engagement_by_media_type.csv")

text("\n### M3.1b — Engagement by Media Format")
text("*Comparing average engagement across video, carousel, image, and unknown formats.*\n")
table(eng_by_media)

# M3.2 — Virality Coefficient
ads_with_likes = ads_eng[ads_eng["likes"].notna() & (ads_eng["likes"] > 0)].copy()
if len(ads_with_likes) > 0:
    ads_with_likes["virality_coefficient"] = (
        ads_with_likes["shares"].fillna(0) / ads_with_likes["likes"]
    )
    virality_by_store = ads_with_likes.groupby("store_name").agg(
        ad_count=("ad_id", "nunique"),
        mean_virality=("virality_coefficient", "mean"),
        median_virality=("virality_coefficient", "median"),
    ).reset_index().round(4)
    virality_by_store = virality_by_store.sort_values("median_virality", ascending=False)
    save_csv(virality_by_store, "A3_virality_by_store.csv")
    text("\n### M3.2 — Virality Coefficient by Advertiser (Top 20)")
    text("*Share-to-like ratio; > 0.10 means high amplification potential.*\n")
    table(virality_by_store.head(20))

# M3.3 — TF-IDF Top Keywords
text("\n### M3.3 — Top Discriminative Keywords in High-Engagement Ads (TF-IDF)")
ad_text_data = ads_eng[ads_eng["ad_body_text"].notna()].copy()
if len(ad_text_data) > 50:
    # Split into top 20% and bottom 20% by engagement
    eng_thresh_high = ad_text_data["total_engagement"].quantile(0.80)
    eng_thresh_low = ad_text_data["total_engagement"].quantile(0.20)
    top_ads = ad_text_data[ad_text_data["total_engagement"] >= eng_thresh_high]
    bottom_ads = ad_text_data[ad_text_data["total_engagement"] <= eng_thresh_low]

    # Combine texts into two "documents"
    top_text = " ".join(top_ads["ad_body_text"].fillna("").astype(str).tolist())
    bottom_text = " ".join(bottom_ads["ad_body_text"].fillna("").astype(str).tolist())

    # Indonesian + English stopwords
    stop_words = [
        "yang", "dan", "di", "ini", "itu", "dengan", "untuk", "dari", "ke",
        "ada", "kamu", "aku", "bisa", "juga", "lebih", "sudah", "udah",
        "ya", "yuk", "nih", "lho", "lagi", "aja", "sih", "nya", "gak",
        "the", "and", "to", "of", "in", "is", "for", "on", "with", "your",
        "you", "this", "that", "are", "was", "not", "but", "have", "has",
        "com", "www", "https", "http", "status", "sistem", "tidak", "aktif",
        "facebook", "instagram", "learn", "more", "shop", "now",
    ]

    tfidf = TfidfVectorizer(
        max_features=200,
        stop_words=stop_words,
        min_df=1,
        ngram_range=(1, 2),
    )
    tfidf_matrix = tfidf.fit_transform([top_text, bottom_text])
    feature_names = tfidf.get_feature_names_out()
    top_scores = tfidf_matrix[0].toarray().flatten()
    bottom_scores = tfidf_matrix[1].toarray().flatten()

    # Keywords distinctive to high-engagement ads
    diff_scores = top_scores - bottom_scores
    keyword_df = pd.DataFrame({
        "keyword": feature_names,
        "tfidf_top_ads": top_scores.round(4),
        "tfidf_bottom_ads": bottom_scores.round(4),
        "difference": diff_scores.round(4),
    })
    keyword_df = keyword_df.sort_values("difference", ascending=False)
    save_csv(keyword_df, "A3_tfidf_keywords.csv")
    text("*Keywords most distinctive to high-engagement ads vs. low-engagement ads.*\n")
    table(keyword_df.head(25))

# Engagement by promo type
eng_by_promo = ads_eng.groupby("promo_type").agg(
    ad_count=("ad_id", "nunique"),
    mean_engagement=("total_engagement", "mean"),
    mean_discount=("discount_percentage", "mean"),
).reset_index().round(2)
eng_by_promo = eng_by_promo.sort_values("mean_engagement", ascending=False)
save_csv(eng_by_promo, "A3_engagement_by_promo_type.csv")

text("\n### M3.3b — Engagement by Promo Type")
table(eng_by_promo)

text(f"\n### Key Findings — Analysis 3")
text(f"- **Total ads analyzed:** {len(ads_eng):,}")
text(f"- **Ads with measurable engagement:** {ads_eng['has_engagement'].sum():,}")
text(f"- **Unique advertisers (store_name):** {ads_eng['store_name'].nunique()}")
text(f"- **Most common media type:** {ads_eng['media_type'].mode().iloc[0] if len(ads_eng['media_type'].mode()) > 0 else 'N/A'}")
text("")

print("  ✓ Analysis 3 complete")


# ======================================================================
# ANALYSIS 4 — Trend Forecasting vs. Market Saturation
# ======================================================================
print("\n" + "=" * 70)
print("ANALYSIS 4 — Trend Forecasting vs. Market Saturation")
print("=" * 70)
section("Analysis 4 — Trend Forecasting vs. Market Saturation")

# M4.2 — Keyword Momentum (linear regression slope per keyword)
keywords = gt_ts["Keyword"].unique()
momentum_results = []

for kw in keywords:
    kw_data = gt_ts[gt_ts["Keyword"] == kw].dropna(subset=["Date", "Search Interest"])
    if len(kw_data) >= 5:
        # Convert dates to ordinal for regression
        x = kw_data["Date"].map(datetime.toordinal).values
        y = kw_data["Search Interest"].values
        slope, intercept, r_value, p_value, std_err = stats.linregress(x, y)
        momentum_results.append({
            "keyword": kw,
            "data_points": len(kw_data),
            "mean_interest": y.mean(),
            "latest_interest": y[-1] if len(y) > 0 else np.nan,
            "slope_per_week": slope * 7,  # convert daily slope to weekly
            "r_squared": r_value ** 2,
            "p_value": p_value,
            "trend_direction": "↑ Rising" if slope > 0 and p_value < 0.05
                               else ("↓ Declining" if slope < 0 and p_value < 0.05
                                     else "→ Stable"),
        })

momentum_df = pd.DataFrame(momentum_results).round(4)
momentum_df = momentum_df.sort_values("slope_per_week", ascending=False)
save_csv(momentum_df, "A4_keyword_momentum.csv")

text("\n### M4.2 — Keyword Momentum (Search Trend Velocity)")
text("*Weekly slope of search interest via linear regression. Positive = growing demand.*\n")
table(momentum_df)

# M4.1 — Demand-Supply Gap Index
product_names_lower = skincare["product_name_clean"].dropna().str.lower()
gap_results = []

for kw in keywords:
    kw_lower = kw.lower()
    sku_count = product_names_lower.str.contains(kw_lower, na=False).sum()
    kw_interest = gt_ts[gt_ts["Keyword"] == kw]["Search Interest"].mean()
    # Normalize
    if sku_count > 0 and kw_interest > 0:
        gap_results.append({
            "keyword": kw,
            "avg_search_interest": round(kw_interest, 1),
            "matching_sku_count": sku_count,
            "demand_supply_ratio": round(kw_interest / max(sku_count, 1), 3),
            "interpretation": (
                "🟢 Underserved (opportunity)" if kw_interest / max(sku_count, 1) > 5
                else ("🟡 Balanced" if kw_interest / max(sku_count, 1) > 1
                      else "🔴 Oversaturated")
            ),
        })
    else:
        gap_results.append({
            "keyword": kw,
            "avg_search_interest": round(kw_interest, 1) if kw_interest else 0,
            "matching_sku_count": sku_count,
            "demand_supply_ratio": np.nan if sku_count == 0 else 0,
            "interpretation": "⚪ No matching products" if sku_count == 0 else "🔴 No search interest",
        })

gap_df = pd.DataFrame(gap_results)
gap_df = gap_df.sort_values("demand_supply_ratio", ascending=False)
save_csv(gap_df, "A4_demand_supply_gap.csv")

text("\n### M4.1 — Demand-Supply Gap Index")
text("*Higher ratio = consumer demand outpacing product supply (market opportunity).*\n")
table(gap_df)

# M4.3 — Category saturation (brand count per keyword match)
saturation_results = []
for kw in keywords:
    kw_lower = kw.lower()
    matching = skincare[product_names_lower.str.contains(kw_lower, na=False)]
    if len(matching) > 0:
        n_brands = matching["brand_clean"].nunique()
        saturation_results.append({
            "keyword": kw,
            "matching_products": len(matching),
            "competing_brands": n_brands,
        })
saturation_df = pd.DataFrame(saturation_results).sort_values("competing_brands", ascending=False)
save_csv(saturation_df, "A4_category_saturation.csv")

text("\n### M4.3 — Category Saturation Index")
text("*Number of competing brands per skincare keyword.*\n")
table(saturation_df.head(25))

# Rising searches summary
text("\n### Breakout & Rising Search Queries")
text("*From Google Trends rising searches — 'Breakout' indicates explosive new interest.*\n")
breakout = gt_rising[gt_rising["Increase Percent"] == "Breakout"].copy()
if len(breakout) > 0:
    table(breakout.head(25))

text(f"\n### Key Findings — Analysis 4")
rising_kw = momentum_df[momentum_df["trend_direction"] == "↑ Rising"]
declining_kw = momentum_df[momentum_df["trend_direction"] == "↓ Declining"]
text(f"- **Total keywords tracked:** {len(keywords)}")
text(f"- **Rising trends (p<0.05):** {len(rising_kw)}")
text(f"- **Declining trends (p<0.05):** {len(declining_kw)}")
text(f"- **Stable trends:** {len(momentum_df) - len(rising_kw) - len(declining_kw)}")
underserved = gap_df[gap_df["interpretation"].str.contains("Underserved", na=False)]
text(f"- **Underserved niches (high demand, low supply):** {len(underserved)}")
text("")

print("  ✓ Analysis 4 complete")


# ======================================================================
# ANALYSIS 5 — Brand Health & Customer Satisfaction
# ======================================================================
print("\n" + "=" * 70)
print("ANALYSIS 5 — Brand Health & Customer Satisfaction")
print("=" * 70)
section("Analysis 5 — Brand Health & Customer Satisfaction")

# M5.1 — Weighted Average Brand Rating
rated = skincare[
    (skincare["rating"].notna()) &
    (skincare["rating"] > 0) &
    (skincare["review_count"].notna()) &
    (skincare["review_count"] > 0)
].copy()

if len(rated) > 0:
    brand_health = rated.groupby("brand_clean").apply(
        lambda g: pd.Series({
            "weighted_avg_rating": np.average(g["rating"], weights=g["review_count"]) if g["review_count"].sum() > 0 else np.nan,
            "simple_avg_rating": g["rating"].mean(),
            "total_reviews": g["review_count"].sum(),
            "total_products": g["record_id"].nunique(),
            "median_price": g["effective_price_min"].median(),
            "avg_price": g["effective_price_min"].mean(),
        })
    ).reset_index()
    brand_health = brand_health.round(2)
    brand_health = brand_health.sort_values("total_reviews", ascending=False)
    save_csv(brand_health, "A5_brand_health.csv")

    text("\n### M5.1 — Brand Health Scorecard (Top 30 by review volume)")
    text("*Weighted rating weights each product's rating by its review count for accuracy.*\n")
    table(brand_health.head(30))

    # M5.2 — Review Velocity proxy (reviews per product)
    brand_health["reviews_per_product"] = (
        brand_health["total_reviews"] / brand_health["total_products"]
    ).round(1)
    top_velocity = brand_health.sort_values("reviews_per_product", ascending=False)
    text("\n### M5.2 — Review Velocity (Reviews per Product, Top 20)")
    text("*Higher values suggest greater sales velocity and consumer engagement.*\n")
    table(top_velocity[["brand_clean", "total_products", "total_reviews",
                        "reviews_per_product", "weighted_avg_rating"]].head(20))

    # M5.3 — Price-to-Rating Relationship
    valid_for_regression = rated[
        (rated["effective_price_min"] > 0) &
        (rated["rating"] > 0)
    ].copy()
    if len(valid_for_regression) >= 30:
        valid_for_regression["log_price"] = np.log(valid_for_regression["effective_price_min"])
        slope, intercept, r, p, se = stats.linregress(
            valid_for_regression["rating"],
            valid_for_regression["log_price"]
        )
        text(f"\n### M5.3 — Price-to-Rating Elasticity")
        text(f"- **Regression:** log(price) = {intercept:.4f} + {slope:.4f} × rating")
        text(f"- **Interpretation:** Each 1.0-point increase in rating is associated with a "
             f"**{(np.exp(slope) - 1) * 100:.1f}% change** in price")
        text(f"- **R² = {r**2:.4f}** | **p-value = {p:.6f}**")
        text(f"- **n = {len(valid_for_regression):,}** products in regression")
        if p < 0.05:
            text(f"- ✅ **Statistically significant** — rating has a measurable association with price")
        else:
            text(f"- ⚠️ **Not statistically significant** — price is driven by factors other than rating")
else:
    text("\n> [!NOTE]\n> Insufficient rating data for brand health analysis.\n")

text(f"\n### Key Findings — Analysis 5")
if len(rated) > 0:
    text(f"- **Products with ratings:** {len(rated):,}")
    text(f"- **Brands with ratings:** {rated['brand_clean'].nunique()}")
    text(f"- **Overall weighted average rating:** {np.average(rated['rating'], weights=rated['review_count']):.2f}")
text("")

print("  ✓ Analysis 5 complete")


# ======================================================================
# ANALYSIS 6 — Ad Campaign Lifecycle & Fatigue
# ======================================================================
print("\n" + "=" * 70)
print("ANALYSIS 6 — Ad Campaign Lifecycle & Fatigue")
print("=" * 70)
section("Analysis 6 — Ad Campaign Lifecycle & Fatigue")

# M6.1 — Median Ad Lifespan
ads_with_duration = ads[
    (ads["ad_duration_days"].notna()) &
    (ads["ad_duration_days"] > 0)
].copy()

if len(ads_with_duration) > 0:
    lifespan_by_store = ads_with_duration.groupby("store_name").agg(
        ad_count=("ad_id", "nunique"),
        mean_days=("ad_duration_days", "mean"),
        median_days=("ad_duration_days", "median"),
        p25_days=("ad_duration_days", lambda x: x.quantile(0.25)),
        p75_days=("ad_duration_days", lambda x: x.quantile(0.75)),
        max_days=("ad_duration_days", "max"),
    ).reset_index().round(1)
    lifespan_by_store = lifespan_by_store.sort_values("median_days", ascending=False)
    save_csv(lifespan_by_store, "A6_ad_lifespan_by_store.csv")

    text("\n### M6.1 — Ad Lifespan by Advertiser (Top 20)")
    text("*Median campaign duration in days. Long lifespans may indicate evergreen content or ad fatigue risk.*\n")
    table(lifespan_by_store.head(20))

    # Overall lifespan distribution
    overall_stats = ads_with_duration["ad_duration_days"].describe().round(1)
    text(f"\n**Overall Ad Lifespan Distribution:**")
    text(f"- Mean: {overall_stats['mean']:.1f} days | Median: {overall_stats['50%']:.1f} days")
    text(f"- IQR: {overall_stats['25%']:.0f} – {overall_stats['75%']:.0f} days")
    text(f"- Max: {overall_stats['max']:.0f} days")

# M6.2 — Creative Refresh Rate (approximation)
text("\n### M6.2 — Ads per Advertiser (Creative Volume)")
ads_per_store = ads.groupby("store_name").agg(
    total_ads=("ad_id", "nunique"),
    active_ads=("ad_status", lambda x: (x == "active").sum()),
).reset_index()
ads_per_store["active_ratio"] = (ads_per_store["active_ads"] / ads_per_store["total_ads"] * 100).round(1)
ads_per_store = ads_per_store.sort_values("total_ads", ascending=False)
save_csv(ads_per_store, "A6_creative_volume_by_store.csv")
text("*Total ad creatives per advertiser and active/total ratio.*\n")
table(ads_per_store.head(20))

# M6.3 — Media Format Distribution per Advertiser
media_dist = ads.groupby(["store_name", "media_type"]).size().reset_index(name="count")
media_pivot = media_dist.pivot_table(
    index="store_name", columns="media_type", values="count", fill_value=0
).reset_index()
media_pivot["total"] = media_pivot.select_dtypes(include="number").sum(axis=1)
media_pivot = media_pivot.sort_values("total", ascending=False)
save_csv(media_pivot, "A6_media_format_distribution.csv")

text("\n### M6.3 — Media Format Distribution (Top 20 Advertisers)")
table(media_pivot.head(20))

text(f"\n### Key Findings — Analysis 6")
text(f"- **Total ads with duration data:** {len(ads_with_duration):,}")
text(f"- **Total unique advertisers:** {ads['store_name'].nunique()}")
text("")

print("  ✓ Analysis 6 complete")


# ======================================================================
# ANALYSIS 7 — Macro-Economic Impact on Beauty Spend
# ======================================================================
print("\n" + "=" * 70)
print("ANALYSIS 7 — Macro-Economic Impact on Beauty Spend")
print("=" * 70)
section("Analysis 7 — Macro-Economic Impact on Beauty Spend")

# M7.1 — E-commerce Historical Growth
bi_ecom_clean = bi_ecom[bi_ecom["Transaction_Value_Trillion_IDR"].notna()].copy()
bi_ecom_clean["YoY_Growth_Pct"] = bi_ecom_clean["Transaction_Value_Trillion_IDR"].pct_change() * 100

text("\n### M7.1 — E-commerce Transaction Value Growth (2014–2025)")
text("*Source: Bank Indonesia historical data.*\n")
table(bi_ecom_clean[["Year", "Transaction_Value_Trillion_IDR", "YoY_Growth_Pct", "Description"]].round(1))

# CAGR calculation
ecom_start = bi_ecom_clean.iloc[0]["Transaction_Value_Trillion_IDR"]
ecom_end = bi_ecom_clean.iloc[-1]["Transaction_Value_Trillion_IDR"]
ecom_years = bi_ecom_clean.iloc[-1]["Year"] - bi_ecom_clean.iloc[0]["Year"]
ecom_cagr = ((ecom_end / ecom_start) ** (1 / ecom_years) - 1) * 100
text(f"\n**E-commerce CAGR ({int(bi_ecom_clean.iloc[0]['Year'])}–{int(bi_ecom_clean.iloc[-1]['Year'])}):** {ecom_cagr:.1f}%")

# M7.2 — BPS E-commerce Summary Stats
text("\n### M7.2 — Indonesia E-commerce Market Structure (2024)")
text("*Source: BPS (Badan Pusat Statistik).*\n")
table(bps_ecom)

# M7.3 — GDP-to-Ecommerce Elasticity (using BI ecom data)
# Merge ecommerce with GDP growth (we'll use ecom growth as a proxy)
if len(bi_ecom_clean) >= 5:
    growth_data = bi_ecom_clean[bi_ecom_clean["YoY_Growth_Pct"].notna()]
    if len(growth_data) >= 3:
        text(f"\n### M7.3 — E-commerce Growth Trajectory Analysis")
        text(f"- **Peak growth year:** {int(growth_data.loc[growth_data['YoY_Growth_Pct'].idxmax(), 'Year'])} "
             f"({growth_data['YoY_Growth_Pct'].max():.1f}%)")
        text(f"- **Lowest growth year:** {int(growth_data.loc[growth_data['YoY_Growth_Pct'].idxmin(), 'Year'])} "
             f"({growth_data['YoY_Growth_Pct'].min():.1f}%)")
        text(f"- **Average annual growth:** {growth_data['YoY_Growth_Pct'].mean():.1f}%")
        text(f"- **2023 contraction:** The market corrected by {abs(growth_data[growth_data['Year']==2023]['YoY_Growth_Pct'].values[0]):.1f}% "
             f"as offline retail resumed post-pandemic")

# M7.4 — Provincial GDP & Internet Penetration (market readiness)
# Clean GDP data
bps_gdp_clean = bps_gdp.copy()
bps_gdp_clean.columns = ["Province", "GDP_per_Capita_Thousand_Rp"]
bps_gdp_clean["GDP_per_Capita_Thousand_Rp"] = (
    bps_gdp_clean["GDP_per_Capita_Thousand_Rp"]
    .astype(str).str.replace(r"\s*\(\*\)", "", regex=True)
    .str.strip()
)
bps_gdp_clean["GDP_per_Capita_Thousand_Rp"] = pd.to_numeric(
    bps_gdp_clean["GDP_per_Capita_Thousand_Rp"], errors="coerce"
)
bps_gdp_clean = bps_gdp_clean.dropna()

# Merge GDP + Internet + Population
provincial = bps_gdp_clean.merge(bps_internet, on="Province", how="inner")
bps_pop_clean = bps_pop[["Province", "Population (Thousands)", "Annual Population Growth Rate"]].copy()
provincial = provincial.merge(bps_pop_clean, on="Province", how="left")
provincial["Population (Thousands)"] = pd.to_numeric(provincial["Population (Thousands)"], errors="coerce")
provincial["Internet_Users_Thousands"] = (
    provincial["Population (Thousands)"] * provincial["Urban_Rural"] / 100
)
provincial = provincial.sort_values("GDP_per_Capita_Thousand_Rp", ascending=False)
save_csv(provincial, "A7_provincial_market_readiness.csv")

text("\n### M7.4 — Provincial Market Readiness Index")
text("*Combines GDP per capita, internet penetration, and population for geographic targeting.*\n")
table(provincial)

# Correlation: GDP vs Internet penetration
if len(provincial) >= 5:
    corr, p_val = stats.spearmanr(
        provincial["GDP_per_Capita_Thousand_Rp"].dropna(),
        provincial["Urban_Rural"].dropna()
    )
    text(f"\n**GDP ↔ Internet Penetration Correlation:**")
    text(f"- Spearman's ρ = {corr:.3f} (p = {p_val:.4f})")
    if abs(corr) > 0.5 and p_val < 0.05:
        text(f"- ✅ Strong {'positive' if corr > 0 else 'negative'} correlation — wealthier provinces have {'higher' if corr > 0 else 'lower'} internet access")
    else:
        text(f"- ⚠️ Weak correlation — GDP and internet penetration are somewhat independent")

text(f"\n### Key Findings — Analysis 7")
text(f"- **E-commerce market CAGR:** {ecom_cagr:.1f}%")
text(f"- **2024 total e-commerce value:** IDR {bi_ecom_clean[bi_ecom_clean['Year']==2024]['Transaction_Value_Trillion_IDR'].values[0]:.0f} Trillion")
text(f"- **Provinces analyzed:** {len(provincial)}")
text("")

print("  ✓ Analysis 7 complete")


# ======================================================================
# ANALYSIS 8 — Digital Payment Infrastructure & Market Readiness
# ======================================================================
print("\n" + "=" * 70)
print("ANALYSIS 8 — Digital Payment Infrastructure & Market Readiness")
print("=" * 70)
section("Analysis 8 — Digital Payment Infrastructure & Market Readiness")

# M8.1 — Digital Payment CAGR
def calc_cagr(df, value_col, year_col="Year"):
    """Calculate CAGR from a time-series DataFrame."""
    df_clean = df[df[value_col].notna()].sort_values(year_col)
    if len(df_clean) < 2:
        return np.nan, None, None
    start_val = df_clean.iloc[0][value_col]
    end_val = df_clean.iloc[-1][value_col]
    n_years = df_clean.iloc[-1][year_col] - df_clean.iloc[0][year_col]
    if start_val <= 0 or n_years <= 0:
        return np.nan, None, None
    cagr = ((end_val / start_val) ** (1 / n_years) - 1) * 100
    return cagr, int(df_clean.iloc[0][year_col]), int(df_clean.iloc[-1][year_col])


# QRIS
qris_cagr, qris_start, qris_end = calc_cagr(bi_qris, "Transaction_Value_Trillion_IDR")
# E-money
emoney_cagr, emoney_start, emoney_end = calc_cagr(bi_emoney, "Transaction_Value_Trillion_IDR")
# Digital banking
dbank_cagr, dbank_start, dbank_end = calc_cagr(bi_dbank, "Digital_Banking_Transaction_Value_Trillion_IDR")

text("\n### M8.1 — Digital Payment Compound Annual Growth Rates (CAGR)")
cagr_summary = pd.DataFrame([
    {"Payment Channel": "QRIS", "CAGR (%)": round(qris_cagr, 1), "Period": f"{qris_start}–{qris_end}"},
    {"Payment Channel": "Electronic Money", "CAGR (%)": round(emoney_cagr, 1), "Period": f"{emoney_start}–{emoney_end}"},
    {"Payment Channel": "Digital Banking", "CAGR (%)": round(dbank_cagr, 1), "Period": f"{dbank_start}–{dbank_end}"},
])
table(cagr_summary)

# QRIS growth trajectory
bi_qris_clean = bi_qris.copy()
bi_qris_clean["Value_YoY_Growth"] = bi_qris_clean["Transaction_Value_Trillion_IDR"].pct_change() * 100
bi_qris_clean["Volume_YoY_Growth"] = bi_qris_clean["Transaction_Volume_Million"].pct_change() * 100
save_csv(bi_qris_clean, "A8_qris_growth.csv")

text("\n### QRIS Growth Trajectory")
text("*Year-over-year growth in QRIS transaction value and volume.*\n")
table(bi_qris_clean.round(1))

# E-money growth
bi_emoney_clean = bi_emoney.copy()
bi_emoney_clean["Value_YoY_Growth"] = bi_emoney_clean["Transaction_Value_Trillion_IDR"].pct_change() * 100
save_csv(bi_emoney_clean, "A8_emoney_growth.csv")

text("\n### Electronic Money Growth Trajectory")
table(bi_emoney_clean[["Year", "Transaction_Volume_Billion",
                        "Transaction_Value_Trillion_IDR", "Value_YoY_Growth", "Description"]].round(1))

# M8.2 — Payment-to-Commerce Conversion Ratio
years_common = set(bi_ecom["Year"]) & set(bi_qris["Year"]) & set(bi_emoney["Year"])
p2c_rows = []
for yr in sorted(years_common):
    ecom_val = bi_ecom[bi_ecom["Year"] == yr]["Transaction_Value_Trillion_IDR"].values
    qris_val = bi_qris[bi_qris["Year"] == yr]["Transaction_Value_Trillion_IDR"].values
    emoney_val = bi_emoney[bi_emoney["Year"] == yr]["Transaction_Value_Trillion_IDR"].values
    dbank_val = bi_dbank[bi_dbank["Year"] == yr]["Digital_Banking_Transaction_Value_Trillion_IDR"].values

    total_digital = (
        (qris_val[0] if len(qris_val) > 0 else 0) +
        (emoney_val[0] if len(emoney_val) > 0 else 0) +
        (dbank_val[0] if len(dbank_val) > 0 else 0)
    )
    ecom_v = ecom_val[0] if len(ecom_val) > 0 else 0
    p2c_rows.append({
        "Year": int(yr),
        "Ecom_Value_T_IDR": ecom_v,
        "Total_Digital_Payment_T_IDR": total_digital,
        "Payment_to_Commerce_Ratio": round(ecom_v / total_digital * 100, 2) if total_digital > 0 else np.nan,
    })

p2c_df = pd.DataFrame(p2c_rows)
save_csv(p2c_df, "A8_payment_to_commerce_ratio.csv")

text("\n### M8.2 — Payment-to-Commerce Conversion Ratio")
text("*What fraction of total digital payment activity flows through e-commerce (%).*\n")
table(p2c_df)

# M8.3 — QRIS User Penetration
indonesia_pop_millions = bps_pop["Population (Thousands)"].astype(float).sum() / 1000
avg_internet_pct = bps_internet["Urban_Rural"].mean()
internet_users_millions = indonesia_pop_millions * avg_internet_pct / 100

qris_latest = bi_qris.sort_values("Year").iloc[-1]
qris_penetration = qris_latest["Number_of_Users_Million"] / internet_users_millions * 100

text(f"\n### M8.3 — QRIS User Penetration Analysis ({int(qris_latest['Year'])})")
text(f"- **Total Indonesian population:** {indonesia_pop_millions:.1f} million")
text(f"- **Average internet penetration:** {avg_internet_pct:.1f}%")
text(f"- **Estimated internet users:** {internet_users_millions:.1f} million")
text(f"- **QRIS registered users:** {qris_latest['Number_of_Users_Million']:.1f} million")
text(f"- **QRIS penetration among internet users:** {qris_penetration:.1f}%")
text(f"- **Headroom remaining:** {100 - qris_penetration:.1f}%")
if qris_penetration < 50:
    text(f"- 🟢 **Significant growth runway** — Over {100 - qris_penetration:.0f}% of internet users have not yet adopted QRIS")
elif qris_penetration < 80:
    text(f"- 🟡 **Moderate growth remaining** — Approaching mass adoption threshold")
else:
    text(f"- 🔴 **Near saturation** — Growth must come from transaction depth, not new user acquisition")

# Combined digital payment landscape
text("\n### Combined Digital Payment Landscape (Latest Year)")
payment_landscape = pd.DataFrame([
    {"Channel": "QRIS", "Value (T IDR)": bi_qris.iloc[-1]["Transaction_Value_Trillion_IDR"],
     "Users/Volume": f'{bi_qris.iloc[-1]["Number_of_Users_Million"]:.1f}M users'},
    {"Channel": "Electronic Money", "Value (T IDR)": bi_emoney.iloc[-1]["Transaction_Value_Trillion_IDR"],
     "Users/Volume": f'{bi_emoney.iloc[-1]["Transaction_Volume_Billion"]:.1f}B txns'},
    {"Channel": "Digital Banking", "Value (T IDR)": bi_dbank.iloc[-1]["Digital_Banking_Transaction_Value_Trillion_IDR"],
     "Users/Volume": f'{bi_dbank.iloc[-1]["Digital_Banking_Transaction_Volume_Billion"]:.1f}B txns'},
    {"Channel": "ATM/Debit", "Value (T IDR)": bi_payment.iloc[-1]["ATM_Debit_Transaction_Value_Trillion"],
     "Users/Volume": "Traditional"},
    {"Channel": "Credit Card", "Value (T IDR)": bi_payment.iloc[-1]["Credit_Card_Transaction_Value_Trillion"],
     "Users/Volume": "Traditional"},
])
table(payment_landscape)

text(f"\n### Key Findings — Analysis 8")
text(f"- **QRIS CAGR:** {qris_cagr:.1f}% ({qris_start}–{qris_end})")
text(f"- **E-money CAGR:** {emoney_cagr:.1f}% ({emoney_start}–{emoney_end})")
text(f"- **Digital Banking CAGR:** {dbank_cagr:.1f}% ({dbank_start}–{dbank_end})")
text(f"- **QRIS user penetration:** {qris_penetration:.1f}% of internet users")
text("")

print("  ✓ Analysis 8 complete")


# ======================================================================
# WRITE FINAL REPORT
# ======================================================================
print("\n" + "=" * 70)
print("WRITING FINAL REPORT")
print("=" * 70)

report_path = BASE_DIR / "analysis_report.md"
with open(report_path, "w", encoding="utf-8") as f:
    f.write("\n".join(REPORT_LINES))

print(f"\n  ✓ Report saved to: {report_path}")

# List all output files
print("\n  Output files generated:")
for p in sorted(OUTPUT_DIR.glob("*.csv")):
    size_kb = p.stat().st_size / 1024
    print(f"    {p.name:<45s} {size_kb:>8.1f} KB")

print(f"\n{'=' * 70}")
print("ALL ANALYSES COMPLETE")
print(f"{'=' * 70}")
