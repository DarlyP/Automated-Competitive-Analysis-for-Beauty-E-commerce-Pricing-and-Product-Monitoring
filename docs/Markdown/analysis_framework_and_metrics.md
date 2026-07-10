# Analytical Framework & Business Metrics Blueprint
### Beauty E-commerce Competitive Intelligence — Indonesia Market

> This document serves as the **master analytical specification**. It maps every business question to its formal metric definitions, explains the statistical reasoning behind each choice, and provides the exact column-level data lineage from source datasets. It is designed for use by data scientists building dashboards and by business stakeholders evaluating strategic decisions.

---

## Dataset Inventory & Variable Catalog

Before diving into the analysis, here is a consolidated inventory of every dataset and the key columns that feed into our metrics.

### Dataset 1 — Skincare Product Data (`04_analysis_ready.csv`)
| Column Group | Key Columns | Description |
|---|---|---|
| **Identity** | `record_id`, `platform`, `sku`, `product_family_id`, `cross_market_product_id` | Unique product identifiers; `cross_market_product_id` enables same-product matching across platforms |
| **Product** | `product_name_clean`, `product_core_name`, `brand_clean`, `category_l1`, `category_l2`, `category_l3` | Cleaned product name, brand, and hierarchical category taxonomy |
| **Sizing** | `size_value`, `size_unit`, `total_content_value`, `total_content_unit`, `pack_count` | Physical product dimensions for unit-economics calculations |
| **Pricing** | `normal_price_raw`, `sale_price_raw`, `effective_price_min`, `effective_price_max`, `discount_amount`, `discount_percent_computed` | Source and computed pricing with min/max ranges |
| **Promo** | `is_promo`, `promo_type`, `promo_label`, `promo_text` | Boolean promotion flag and categorical mechanism |
| **Market Comparison** | `market_min_price`, `market_max_price`, `market_median_price`, `price_gap_to_market_min`, `price_index_vs_market_median`, `is_market_cheapest`, `price_rank` | Pre-computed competitive positioning metrics |
| **Quality** | `rating`, `review_count` | Consumer satisfaction signals |
| **Eligibility Flags** | `price_analysis_eligible`, `promo_analysis_eligible`, `market_comparison_eligible`, `category_analysis_ready` | Boolean gates for which records to include in each analysis |
| **Temporal** | `snapshot_date`, `scraped_at_utc` | Observation timestamps |
| **Metadata** | `source_file`, `pipeline_run_id` | Data lineage tracing |

**Record count:** ~29,577 rows | **Platforms represented:** WATSONS (and others via `source_file`)

---

### Dataset 2 — Facebook Ads (`final_merged_cleaned_ads.csv`)
| Column Group | Key Columns | Description |
|---|---|---|
| **Identity** | `ad_id`, `platform`, `store_name`, `page_name` | Unique ad and advertiser identifiers |
| **Creative** | `ad_title`, `ad_body_text`, `ad_cta`, `media_type`, `media_url` | Ad copy, call-to-action, and media format (video/carousel/image) |
| **Product** | `product_name`, `brand`, `product_category` | Extracted product mentions from ad copy |
| **Pricing** | `price_original`, `price_promo`, `discount_percentage`, `price_currency` | Advertised price points and discounts |
| **Promo** | `promo_type`, `promo_keywords` | Classified promo mechanism and keyword extraction |
| **Lifecycle** | `ad_start_date`, `ad_end_date`, `ad_status`, `ad_duration_days` | Campaign duration and current state |
| **Targeting** | `target_country`, `target_age_range`, `target_gender` | Audience targeting parameters |
| **Engagement** | `impressions_range`, `likes`, `comments`, `shares`, `views` | Performance metrics |

**Record count:** ~24,368 rows | **Scrape date:** 2026-07-02

---

### Dataset 3 — Google Trends (3 files)
| File | Key Columns | Description |
|---|---|---|
| `all_time_series_data.csv` | `Date`, `Search Interest`, `Keyword` | Weekly search interest (0–100 index) per skincare keyword |
| `all_top_searches_data.csv` | `Related Query`, `Search Interest`, `increase percent`, `Keyword` | Top related queries with growth rates |
| `all_rising_searches_data.csv` | `Related Query`, `Search Interest`, `Increase Percent`, `Keyword` | Breakout and rapidly rising queries |

**Record count:** ~3,720 time-series rows; ~3,109 related-query rows each

---

### Dataset 4 — Bank Indonesia (5 files)
| File | Key Columns | Time Span |
|---|---|---|
| `Ecommerce_Historical_EN.csv` | `Year`, `Transaction_Value_Trillion_IDR` | 2014–2025 |
| `QRIS_Historical_EN.csv` | `Year`, `Transaction_Volume_Million`, `Transaction_Value_Trillion_IDR`, `Number_of_Users_Million`, `Number_of_Merchants_Million` | 2019–2025 |
| `Electronic_Money_Historical_EN.csv` | `Year`, `Transaction_Volume_Billion`, `Transaction_Value_Trillion_IDR` | 2012–2025 |
| `Digital_Banking_Transactions_2019_2024_EN.csv` | `Year`, `Digital_Banking_Transaction_Volume_Billion`, `Digital_Banking_Transaction_Value_Trillion_IDR` | 2017–2025 |
| `Payment_System_Statistics_Summary_EN.csv` | `Year`, `ATM_Debit_Transaction_Value_Trillion`, `Credit_Card_Transaction_Value_Trillion` | 2017–2025 |

---

### Dataset 5 — BPS / Statistics Indonesia (6 files)
| File | Key Columns | Granularity |
|---|---|---|
| `bps_ecommerce_statistics_2024.csv` | `Indicator`, `Value`, `Unit` | National aggregates |
| `Consumer Price Index...Personal Care...2026_EN.csv` | 150 regency/city × monthly CPI for Personal Care sub-groups | City × Month |
| `Average per Capita Monthly Expenditure...2011-2025_EN.csv` | `Province`, Food / Non-food / Total (2011–2025) | Province × Year |
| `Gross Regional Domestic Product per Capita...2024_EN.csv` | `Province`, `GDP per Capita (Thousand Rp)` | Province |
| `Population...2025_EN.csv` | `Province`, `Population`, `Growth Rate`, `Density`, `Sex Ratio` | Province |
| `Population Percentage...Internet...2024_EN.csv` | `Province`, `Urban`, `Rural`, `Urban+Rural` | Province |

---

## Analysis 1 — Pricing & Promotional Strategy Effectiveness

### Business Question
> How do different beauty brands structure their pricing and discounts to acquire customers, and what promotional mechanics yield the best return?

### Why This Matters (Business Perspective)
In Indonesian beauty e-commerce, consumers routinely comparison-shop across platforms. A brand's pricing architecture—its base price, typical markdown depth, and promotional mechanics—is the single largest lever for conversion. Understanding whether a competitor leans on shallow-but-frequent discounts (a "Hi-Lo" strategy) versus rare deep cuts ("EDLP with burst promotions") directly informs your own Go-To-Market. The ad data adds a layer: it tells you not just what brands *do* price-wise, but what they *communicate* to consumers—and whether the communicated discount matches the actual shelf price.

### Metric Definitions & Statistical Rationale

#### M1.1 — Average Discount Depth (%)
| Attribute | Detail |
|---|---|
| **Formula** | `MEAN(discount_percent_computed)` grouped by `brand_clean` — filter: `price_analysis_eligible = true AND is_promo = true` |
| **Source Columns** | `04_analysis_ready.csv` → `discount_percent_computed`, `brand_clean`, `is_promo`, `price_analysis_eligible` |
| **Statistical Rationale** | We use the **arithmetic mean** rather than the median here because discount distributions in beauty are typically unimodal and moderately right-skewed. The mean captures the "gravity center" of promotional aggressiveness. However, always report with **standard deviation** and **IQR** to detect brands that mix light (5–10%) and deep (40–60%) discounts—a bimodal pattern the mean alone would mask. |
| **Business Rationale** | A brand averaging 35% discount depth is playing a fundamentally different game than one averaging 15%. The former is likely a mass-market acquisition play; the latter suggests premium positioning with selective promotions. When benchmarked against the industry median, this metric tells you whether a competitor is "buying market share" through aggressive pricing. |

#### M1.2 — Promo Participation Rate
| Attribute | Detail |
|---|---|
| **Formula** | `COUNT(is_promo = true) / COUNT(*)` grouped by `brand_clean` — filter: `price_analysis_eligible = true` |
| **Source Columns** | `04_analysis_ready.csv` → `is_promo`, `brand_clean`, `price_analysis_eligible` |
| **Statistical Rationale** | This is a **proportion estimate**. With large sample sizes (hundreds of SKUs per brand), the standard error is small enough to make brand-to-brand comparisons meaningful. For brands with fewer than 30 eligible SKUs, flag the estimate as having a wide **Wilson confidence interval** and avoid definitive ranking. |
| **Business Rationale** | A brand running promotions on 80% of its catalog signals an "always-on sale" strategy that erodes perceived brand value over time. Conversely, a 10% rate signals premium exclusivity. This metric is a leading indicator of brand health: chronically high promo rates often precede margin compression and retail delisting. |

#### M1.3 — Promo Mechanic Distribution
| Attribute | Detail |
|---|---|
| **Formula** | `COUNT(*) per promo_type / COUNT(is_promo = true)` grouped by `brand_clean` |
| **Source Columns** | `04_analysis_ready.csv` → `promo_type` values include: `PRICE_DISCOUNT`, `PERCENT_DISCOUNT`, `SET`, and others |
| **Statistical Rationale** | This produces a **categorical frequency distribution** (effectively a contingency table: brand × promo_type). Use a **chi-squared test of independence** to determine whether certain brands statistically prefer certain promo types vs. random allocation. A Cramér's V > 0.3 would indicate a strong brand-specific promotional personality. |
| **Business Rationale** | Different promo mechanics serve different strategic goals. `PRICE_DISCOUNT` (fixed-amount off) tends to work better for low-ticket items under Rp100,000 because "Rp20,000 OFF" feels tangible. `PERCENT_DISCOUNT` (e.g., "–35%") has stronger psychological impact on mid-to-high ticket items above Rp200,000. `SET` and `BUNDLE` promos increase basket size (AOV) by forcing multi-unit purchases. Knowing which lever a competitor pulls most tells you how to counter-position. |

#### M1.4 — Advertised Discount vs. Actual Shelf Discount Gap
| Attribute | Detail |
|---|---|
| **Formula** | `discount_percentage` (from ads) − `discount_percent_computed` (from product data), matched by `brand` |
| **Source Columns** | `final_merged_cleaned_ads.csv` → `discount_percentage`, `brand`; `04_analysis_ready.csv` → `discount_percent_computed`, `brand_clean` |
| **Statistical Rationale** | Compute a **paired-sample mean difference** per brand. Use a **Wilcoxon signed-rank test** (non-parametric, since discount gaps are likely non-normal) to determine if brands systematically over-promise in ads versus what they deliver on shelf. A significant positive gap = inflated ad claims. |
| **Business Rationale** | Indonesian consumer protection law (UU No. 8/1999) and platform policies penalize misleading discount claims. More practically, a brand that advertises "Diskon s.d. 70%" but only delivers 25% on-shelf is setting up consumer disappointment and high return rates. Conversely, a brand that under-promises and over-delivers earns trust and repeat purchases. |

---

## Analysis 2 — Cross-Platform Price Parity & Channel Strategy

### Business Question
> Are brands maintaining strict price parity for identical products across all e-commerce platforms, or do they allow channel-specific undercutting?

### Why This Matters (Business Perspective)
Multi-platform pricing is one of the most contentious issues in Indonesian e-commerce. Brands sign MAP (Minimum Advertised Price) agreements with distributors, but enforcement is weak. A brand that loses control of its pricing across Shopee, Tokopedia, and Watsons ends up in a "race to the bottom" where no channel is profitable. This analysis identifies which brands have tight pricing discipline and which are leaking margin.

### Metric Definitions & Statistical Rationale

#### M2.1 — Price Dispersion Index (Coefficient of Variation)
| Attribute | Detail |
|---|---|
| **Formula** | `CV = σ(effective_price_min) / μ(effective_price_min)` per `cross_market_product_id` — filter: `market_comparison_eligible = true` |
| **Source Columns** | `04_analysis_ready.csv` → `cross_market_product_id`, `effective_price_min`, `platform`, `market_comparison_eligible` |
| **Statistical Rationale** | The **coefficient of variation (CV)** is preferred over raw standard deviation because it normalizes for the price level of each product. A Rp5,000 deviation on a Rp50,000 moisturizer (CV=10%) is strategically different from Rp5,000 on a Rp500,000 serum (CV=1%). Products with CV < 2% have near-perfect parity. CV > 15% indicates severe channel conflict. |
| **Business Rationale** | Investors and brand managers use price dispersion as a proxy for channel governance maturity. High dispersion signals unauthorized resellers, grey-market imports, or platform-subsidized pricing that the brand can't control. Low dispersion signals a well-managed omnichannel strategy. |

#### M2.2 — Platform Cheapest Win Rate
| Attribute | Detail |
|---|---|
| **Formula** | `COUNT(is_market_cheapest = true) / COUNT(market_comparison_ready = true)` grouped by `platform` |
| **Source Columns** | `04_analysis_ready.csv` → `is_market_cheapest`, `platform`, `market_comparison_ready` |
| **Statistical Rationale** | This is a **binomial proportion** with each product-comparison constituting a Bernoulli trial. For robust platform-vs-platform comparisons, use **Fisher's exact test** (if only 2 platforms) or a **chi-squared goodness-of-fit** (if 3+). A platform winning > 50% of cheapest-price matchups is structurally undercutting the market. |
| **Business Rationale** | The platform that most frequently wins the "cheapest price" competition attracts the highest volume of price-sensitive consumers. If Shopee wins 60% of the time, that's where you need your strongest marketing presence—and where you may need to match prices to avoid losing sales. |

#### M2.3 — Price Gap to Market Minimum (IDR)
| Attribute | Detail |
|---|---|
| **Formula** | `price_gap_to_market_min` — already pre-computed in dataset |
| **Source Columns** | `04_analysis_ready.csv` → `price_gap_to_market_min`, `brand_clean`, `platform` |
| **Statistical Rationale** | Analyze the **distribution shape** (histogram + KDE plot) of this column per platform. A platform with a thick right tail means it systematically charges above the market floor. Use **Kruskal-Wallis H-test** to confirm whether median price gaps differ significantly across platforms. |
| **Business Rationale** | This metric quantifies, in absolute rupiah, how much a consumer overpays on a specific platform. It is directly actionable for media allocation: if your product has a Rp30,000 gap on Platform A versus Rp0 on Platform B, Platform B will convert better for price-conscious traffic. |

---

## Analysis 3 — Advertising Creative & Engagement ROI

### Business Question
> Which ad creatives, messaging angles, and promotional triggers generate the highest organic engagement and consumer interest on social media?

### Why This Matters (Business Perspective)
Facebook and Instagram ad costs in Indonesia have risen 30%+ year-over-year due to competition among D2C beauty brands. High-engagement ads earn lower CPM through Meta's relevance score algorithm, so understanding what drives organic interaction isn't just a vanity metric—it directly reduces customer acquisition cost (CAC).

### Metric Definitions & Statistical Rationale

#### M3.1 — Engagement Rate per Ad
| Attribute | Detail |
|---|---|
| **Formula** | `(likes + comments + shares) / views` per `ad_id` — where `views > 0` |
| **Source Columns** | `final_merged_cleaned_ads.csv` → `likes`, `comments`, `shares`, `views`, `ad_id` |
| **Statistical Rationale** | Engagement rate follows a **log-normal distribution** (most ads get low engagement, a few go viral). Report the **geometric mean** rather than the arithmetic mean to avoid distortion from viral outliers. Segment by `media_type` and `promo_type` and use **Mann-Whitney U tests** to compare whether video ads outperform carousels, or discount ads outperform non-discount ads. |
| **Business Rationale** | Meta's algorithm uses relative engagement rate to decide which ads get cheaper distribution. A beauty ad with 2× the category-average engagement rate can reach the same audience at roughly 40% lower CPM. This is the single most important efficiency metric for paid social. |

#### M3.2 — Virality Coefficient (Share-to-Like Ratio)
| Attribute | Detail |
|---|---|
| **Formula** | `shares / likes` per `ad_id` — where `likes > 0` |
| **Source Columns** | `final_merged_cleaned_ads.csv` → `shares`, `likes` |
| **Statistical Rationale** | This ratio captures the **amplification potential** of content. A "like" is passive approval; a "share" is active endorsement. The distribution is typically heavily zero-inflated (many ads get zero shares), so use a **zero-inflated Poisson** or **hurdle model** if building a predictive model for shareability. For descriptive analysis, report the median among ads with ≥1 share. |
| **Business Rationale** | Shared content earns free organic reach—essentially unpaid impressions. In the Indonesian beauty space, a share usually means a consumer is recommending the product to a friend, which carries 4× the trust of a brand's own ad. Ads with a virality coefficient above 0.10 (10 shares per 100 likes) are worth doubling down on with additional budget. |

#### M3.3 — Top-Performing Ad Keyword TF-IDF Score
| Attribute | Detail |
|---|---|
| **Formula** | Compute **TF-IDF** on `ad_body_text` after tokenization and stopword removal. Rank terms by their TF-IDF score within the top 10% most-engaging ads vs. the bottom 10%. |
| **Source Columns** | `final_merged_cleaned_ads.csv` → `ad_body_text`, `likes`, `comments`, `shares` |
| **Statistical Rationale** | Simple keyword frequency counts are misleading because common words like "diskon" appear in nearly every ad. **TF-IDF** (Term Frequency × Inverse Document Frequency) penalizes ubiquitous terms and surfaces words that are *distinctively* associated with high-performing ads. This is the industry-standard NLP technique for discriminative keyword extraction. |
| **Business Rationale** | If "GRATIS Ongkir" (free shipping) has a high TF-IDF score in top-performing ads but not in underperformers, it tells you that free shipping messaging is a key conversion driver. This directly informs ad copywriting guidelines for your creative team. |

---

## Analysis 4 — Trend Forecasting vs. Market Saturation

### Business Question
> Are current consumer search trends (demand) adequately met by the available product offerings (supply), or are there underserved micro-niches?

### Why This Matters (Business Perspective)
Product development lead time in beauty is 6–18 months. By the time you develop a product for a trend, the trend may be dead. Google Trends gives you a **demand signal** with weekly granularity, and your product data gives you the **supply response**. The gap between the two is where market opportunity (or oversaturation) lives.

### Metric Definitions & Statistical Rationale

#### M4.1 — Demand-Supply Gap Index
| Attribute | Detail |
|---|---|
| **Formula** | `(Normalized Search Interest for Keyword K) / (Count of SKUs containing Keyword K in product_name_clean)` |
| **Source Columns** | `all_time_series_data.csv` → `Search Interest`, `Keyword`; `04_analysis_ready.csv` → `product_name_clean` (fuzzy-matched against Keywords) |
| **Statistical Rationale** | Both numerator and denominator should be **min-max normalized** to [0, 1] before computing the ratio, because search interest is indexed (0–100) while SKU counts are unbounded. A ratio > 1.5 signals demand outpacing supply. A ratio < 0.5 signals oversupply. Use **Spearman rank correlation** between search interest rank and SKU count rank to test whether the market is generally efficient at matching supply to demand (ρ close to 1) or inefficient (ρ close to 0). |
| **Business Rationale** | A keyword like "Retinol" with a Demand-Supply Gap > 2.0 means consumers are actively searching for retinol products, but the e-commerce shelves are relatively empty. This is a clear signal for new product development or SKU expansion. Conversely, a gap < 0.3 for "Niacinamide" might mean the market is flooded and new entrants face intense competition. |

#### M4.2 — Keyword Momentum (Trend Velocity)
| Attribute | Detail |
|---|---|
| **Formula** | Fit a **linear regression** `Search Interest ~ Date` per `Keyword`. The slope coefficient β₁ represents the average weekly change in search interest. |
| **Source Columns** | `all_time_series_data.csv` → `Date`, `Search Interest`, `Keyword` |
| **Statistical Rationale** | A simple OLS slope captures the **monotonic trend** component. Report the slope, its **p-value** (is the trend statistically significant?), and **R²** (how much of the variance is explained by the linear trend vs. noise/seasonality). For keywords with strong seasonality (e.g., sunscreen peaking in summer), augment with a **seasonal decomposition** (STL) before computing the trend slope. |
| **Business Rationale** | A positive and statistically significant slope means the trend is accelerating—this is the time to invest. A flat slope (p > 0.05) means the trend is mature and stable—safe to compete but no first-mover advantage. A negative slope means the trend is dying—do not invest in new SKU development. |

#### M4.3 — Category Saturation Index
| Attribute | Detail |
|---|---|
| **Formula** | `COUNT(DISTINCT brand_clean)` per `category_l2` — filter: products containing trend keyword in `product_name_clean` |
| **Source Columns** | `04_analysis_ready.csv` → `brand_clean`, `category_l2`, `product_name_clean` |
| **Statistical Rationale** | This is a simple **frequency count**, but its power comes from the cross-tabulation with Demand-Supply Gap. Use a **Herfindahl-Hirschman Index (HHI)** on brand market shares within each category to distinguish between saturated *and* fragmented markets (high brand count, low HHI = opportunity for consolidation) versus saturated *and* concentrated markets (high brand count, high HHI = dominated by 2–3 leaders). |
| **Business Rationale** | Entering a category with 50 competing brands is different from entering one with 5. But even a 50-brand category is enterable if no single brand holds >20% share (fragmented). The HHI tells you whether there is room for a new entrant to capture meaningful share or whether incumbents have locked up the market. |

---

## Analysis 5 — Brand Health & Customer Satisfaction

### Business Question
> How do competitor brands rank in terms of consumer satisfaction, and does a high volume of reviews correlate with premium pricing power?

### Why This Matters (Business Perspective)
In beauty e-commerce, **review count** is a proxy for sales volume (typically 1–5% of buyers leave reviews). **Rating** is a proxy for product-market fit. Together, they constitute "brand health"—the accumulated equity that allows a brand to charge a premium or maintain sales without heavy discounting. Understanding the rating-price relationship quantifies the financial value of customer trust.

### Metric Definitions & Statistical Rationale

#### M5.1 — Weighted Average Brand Rating
| Attribute | Detail |
|---|---|
| **Formula** | `SUM(rating × review_count) / SUM(review_count)` grouped by `brand_clean` — filter: `rating IS NOT NULL AND review_count > 0` |
| **Source Columns** | `04_analysis_ready.csv` → `rating`, `review_count`, `brand_clean` |
| **Statistical Rationale** | An unweighted mean would give equal influence to a product with 2 reviews (noisy) and one with 5,000 reviews (stable). **Review-count weighting** is a form of **precision weighting** analogous to inverse-variance weighting in meta-analysis. This gives a more reliable brand-level estimate. Report with a **bootstrap 95% confidence interval** (resample at product level, 1,000 iterations) to quantify uncertainty. |
| **Business Rationale** | A brand with a weighted rating of 4.7 can sustain a 15–20% price premium over a brand at 4.2, because reviews are the primary trust signal in Indonesian e-commerce. This metric is directly used by platform search algorithms (Shopee, Tokopedia) to rank products—so it also functions as a visibility metric. |

#### M5.2 — Review Velocity (Monthly Review Run Rate)
| Attribute | Detail |
|---|---|
| **Formula** | `review_count / (DAYS_SINCE(earliest_snapshot_date, latest_snapshot_date) / 30)` per product, then aggregated as `SUM` per brand |
| **Source Columns** | `04_analysis_ready.csv` → `review_count`, `snapshot_date`, `brand_clean` |
| **Statistical Rationale** | This is a **rate estimate** (events per unit time). For brands with a single snapshot, use the snapshot-to-listing-age ratio as a denominator estimate. Report as **reviews per month per brand**. Higher review velocity at equal rating = higher sales velocity. Use as a **leading indicator** for market share changes: a sudden velocity increase typically precedes a price increase (confidence) or inventory expansion. |
| **Business Rationale** | Brands measure "review velocity" as a proxy for sales momentum. A 50% increase in monthly reviews for Brand X means they are likely gaining market share. This is an early-warning system: you spot competitive threats 60–90 days before they show up in financial results. |

#### M5.3 — Price-to-Rating Elasticity
| Attribute | Detail |
|---|---|
| **Formula** | Regress `log(effective_price_min) ~ rating + category_l1 + size_value` using **OLS** |
| **Source Columns** | `04_analysis_ready.csv` → `effective_price_min`, `rating`, `category_l1`, `size_value` |
| **Statistical Rationale** | The log-transformation of price accounts for the **multiplicative** nature of pricing (a 10% premium, not a fixed Rp10,000 premium). Category and size controls ensure we're comparing apples to apples. The coefficient on `rating` tells you: "For each 0.1-point increase in rating, the expected price increases by β₁ × 10%." Use **heteroscedasticity-robust standard errors (HC3)** since price variance typically increases with price level. |
| **Business Rationale** | If the elasticity coefficient shows that a 0.5-point rating improvement is associated with a Rp15,000 price premium on a Rp100,000 product (15% premium), then investing in product quality and review management yields a quantifiable return. This directly informs the ROI calculation for quality improvement initiatives. |

---

## Analysis 6 — Ad Campaign Lifecycle & Fatigue

### Business Question
> What is the optimal duration for running a promotional ad campaign before it experiences ad fatigue and diminishing returns?

### Why This Matters (Business Perspective)
Media budgets are finite. Every day an exhausted creative runs is a day of wasted spend—higher CPM, lower CTR, and negative brand sentiment. Understanding the industry-standard "refresh window" lets you plan creative production pipelines and optimize media plans proactively rather than reactively.

### Metric Definitions & Statistical Rationale

#### M6.1 — Median Ad Lifespan (Days)
| Attribute | Detail |
|---|---|
| **Formula** | `MEDIAN(ad_duration_days)` grouped by `store_name` — filter: `ad_duration_days > 0 AND ad_duration_days IS NOT NULL` |
| **Source Columns** | `final_merged_cleaned_ads.csv` → `ad_duration_days`, `store_name` |
| **Statistical Rationale** | We use the **median** instead of the mean because ad durations are heavily right-skewed: most ads run 7–14 days, but some "evergreen" ads run 300+ days. The mean would be inflated by these outliers. Report with the **25th and 75th percentiles (IQR)** to characterize the typical range. Additionally, fit a **Kaplan-Meier survival curve** treating ad "death" (end date) as the event to visualize the probability of an ad surviving past day N. |
| **Business Rationale** | If the industry median is 14 days but the 75th percentile is 60 days, it means 25% of brands run ads significantly longer. Understanding where your competitors sit on this distribution tells you whether you're under-refreshing (wasting spend) or over-refreshing (wasting creative production resources). |

#### M6.2 — Creative Refresh Rate
| Attribute | Detail |
|---|---|
| **Formula** | `COUNT(DISTINCT ad_id WHERE ad_start_date in quarter) / COUNT(DISTINCT ad_id WHERE ad_status = 'active')` per `store_name` |
| **Source Columns** | `final_merged_cleaned_ads.csv` → `ad_id`, `ad_start_date`, `ad_status`, `store_name` |
| **Statistical Rationale** | This approximates the **creative turnover rate**. A ratio of 3.0 means a brand launches 3× as many new creatives per quarter as it has concurrently active—indicating high refresh discipline. A ratio below 1.0 means creatives are stagnating. |
| **Business Rationale** | Top-performing beauty brands (e.g., Somethinc, NPURE) typically maintain a refresh rate of 2–4× per quarter. Lower rates correlate with declining ROAS as audiences fatigue on stale creatives. This metric is directly plannable: your creative team needs to produce N new ad sets per quarter to maintain the target refresh rate. |

#### M6.3 — Media Format Distribution
| Attribute | Detail |
|---|---|
| **Formula** | `COUNT(*) per media_type / COUNT(*)` grouped by `store_name` |
| **Source Columns** | `final_merged_cleaned_ads.csv` → `media_type` (values: `video`, `carousel`, `image`, `unknown`) |
| **Statistical Rationale** | Cross-tabulate `media_type × engagement_rate_quartile` and run a **chi-squared test of independence** to determine whether certain media formats are statistically associated with higher engagement. If the test is significant, compute **adjusted residuals** to identify which specific format × engagement cells are over/under-represented. |
| **Business Rationale** | Video ads typically cost 2–3× more to produce than static images but often deliver 5–10× the engagement in beauty. This metric tells you if your competitors have already shifted to video-first strategies, and whether the data supports following suit. |

---

## Analysis 7 — Macro-Economic Impact on Beauty Spend

### Business Question
> How do changes in consumer purchasing power and inflation impact the growth trajectory of the personal care e-commerce sector?

### Why This Matters (Business Perspective)
Beauty is classified as a "semi-discretionary" spend category. Understanding whether Indonesian beauty e-commerce follows the "Lipstick Effect" (consumers trade up to affordable luxuries during downturns) or contracts with the economy determines long-term investment thesis viability. This analysis directly supports fundraising decks, board presentations, and market-sizing exercises.

### Metric Definitions & Statistical Rationale

#### M7.1 — Personal Care CPI Trend
| Attribute | Detail |
|---|---|
| **Formula** | Monthly CPI value for "Personal Care" sub-group, averaged across 150 regency/cities |
| **Source Columns** | `Consumer Price Index...Personal Care...2026_EN.csv` → Monthly columns under "Personal Care" sub-group |
| **Statistical Rationale** | The CPI is a **Laspeyres-type index** with base year 2022=100. Track the **month-over-month (MoM)** and **year-over-year (YoY)** changes. Apply **seasonal adjustment** (X-13 ARIMA-SEATS) to separate true inflation from seasonal fluctuations (e.g., Ramadan-driven beauty spend spikes). The cross-city variation gives a **geographic inflation heat map** useful for regional pricing strategy. |
| **Business Rationale** | If personal care inflation is running at 8% YoY but your brand has only raised prices 3%, your real margin is shrinking. Conversely, if you've raised prices 10% while CPI moved 5%, you have genuine pricing power. This is the most critical input for annual pricing reviews. |

#### M7.2 — E-commerce Penetration per Internet User
| Attribute | Detail |
|---|---|
| **Formula** | `(Total E-commerce Transaction Value) / (Population × Internet Penetration Rate)` per province |
| **Source Columns** | `Ecommerce_Historical_EN.csv` → `Transaction_Value_Trillion_IDR`; `Population...2025_EN.csv` → `Population`; `Population Percentage...Internet...2024_EN.csv` → `Urban+Rural` |
| **Statistical Rationale** | This is a **per-capita normalization** that accounts for both population size and digital access. Without it, Java would always appear dominant simply because of its population. Use **rank-order correlation (Spearman's ρ)** between this metric and GDP per capita to test the hypothesis that richer provinces spend proportionally more online. |
| **Business Rationale** | Provinces with high internet penetration but low e-commerce spend per user (e.g., East Nusa Tenggara) represent **untapped markets**—consumers are online but haven't started shopping online. These are prime targets for market entry campaigns. Provinces with high spend per user but slowing growth (e.g., DKI Jakarta) are saturated but still important for revenue maintenance. |

#### M7.3 — GDP-to-Ecommerce Elasticity
| Attribute | Detail |
|---|---|
| **Formula** | `%Δ Ecommerce Transaction Value / %Δ GDP per Capita` using the historical time series |
| **Source Columns** | `Ecommerce_Historical_EN.csv` → `Transaction_Value_Trillion_IDR`; `Gross Regional Domestic Product per Capita...2024_EN.csv` |
| **Statistical Rationale** | This is the **arc elasticity** of e-commerce demand with respect to income. Elasticity > 1.0 means e-commerce is a "luxury" (grows faster than income). Elasticity between 0 and 1 means it's a "necessity." Elasticity < 0 means it's countercyclical. Use the **log-log regression** `ln(Ecom) ~ ln(GDP)` for a point-elasticity estimate. |
| **Business Rationale** | If elasticity = 1.8, then for every 1% increase in GDP, e-commerce grows 1.8%. This is an extraordinary growth multiplier that justifies aggressive market entry. If elasticity = 0.3, growth is GDP-independent—you're in a utility-like market where growth comes from penetration, not affluence. |

#### M7.4 — Expenditure Share for Non-Food (Beauty Proxy)
| Attribute | Detail |
|---|---|
| **Formula** | `Non-food Expenditure / Total Expenditure` per province over time (2011–2025) |
| **Source Columns** | `Average per Capita Monthly Expenditure...2011-2025_EN.csv` → Non-food, Total columns per province |
| **Statistical Rationale** | According to **Engel's Law**, as income rises, the share of food expenditure falls and non-food (including personal care) rises. Track this ratio over time per province. A province where non-food share is rising rapidly is transitioning into a "beauty-ready" consumer economy. Use **panel regression** with province fixed effects to control for time-invariant regional characteristics. |
| **Business Rationale** | This is a macro-level indicator of market maturity. In 2025, provinces where non-food expenditure exceeds 50% of total are structurally ready for premium beauty products. Provinces still at 40% are better served with mass-market, value-oriented beauty lines. |

---

## Analysis 8 — Digital Payment Infrastructure & Market Readiness

### Business Question
> How does the penetration of digital payments (QRIS, E-money) dictate the ceiling for e-commerce expansion, and which regions are primed for growth?

### Why This Matters (Business Perspective)
There is a structural dependency: consumers cannot buy from e-commerce platforms if they lack a frictionless payment method. QRIS, e-money, and digital banking are the **enabling infrastructure** of beauty e-commerce. Their adoption curves are leading indicators—they tell you *where* the market will grow 12–24 months before the growth materializes in actual e-commerce transaction data.

### Metric Definitions & Statistical Rationale

#### M8.1 — Digital Payment CAGR
| Attribute | Detail |
|---|---|
| **Formula** | `CAGR = (Value_End / Value_Start)^(1/Years) − 1` for QRIS, E-money, and Digital Banking separately |
| **Source Columns** | `QRIS_Historical_EN.csv`; `Electronic_Money_Historical_EN.csv`; `Digital_Banking_Transactions_2019_2024_EN.csv` |
| **Statistical Rationale** | **CAGR** smooths out annual volatility and gives a single annualized growth rate. However, it assumes constant growth, which doesn't hold for QRIS (exponential S-curve adoption). Supplement CAGR with a **Gompertz or logistic growth model** fitted to the time series to estimate when the adoption curve will plateau (inflection point). The Gompertz model is preferred for technology adoption curves because it allows asymmetric growth (fast ramp, slow saturation). |
| **Business Rationale** | QRIS grew at a 181% CAGR from 2019–2024. If this holds, it will saturate within 2–3 years. For beauty brands, this means the window to acquire "newly digital" consumers is closing fast—the first-mover advantage is shrinking. Conversely, if the Gompertz model predicts the inflection hasn't been reached yet, there's still time to ride the wave. |

#### M8.2 — Payment-to-Commerce Conversion Ratio
| Attribute | Detail |
|---|---|
| **Formula** | `E-commerce Transaction Value / (QRIS Value + E-money Value + Digital Banking Value)` per year |
| **Source Columns** | `Ecommerce_Historical_EN.csv`; `QRIS_Historical_EN.csv`; `Electronic_Money_Historical_EN.csv`; `Digital_Banking_Transactions_2019_2024_EN.csv` |
| **Statistical Rationale** | This ratio captures **what fraction of total digital payment activity flows through e-commerce** (vs. offline merchants, transport, etc.). Track this ratio over time. A rising ratio means e-commerce is capturing an increasing share of digital payments—the channel is winning vs. offline. A falling ratio means digital payments are growing fastest in non-commerce contexts. Use **OLS regression on the time series** to determine if the trend is statistically significant. |
| **Business Rationale** | If the ratio is 0.08 (8%), it means 92% of digital payment value goes to non-commerce use cases. That is an enormous untapped potential: as consumers become comfortable paying digitally for groceries and transport, their comfort with paying for beauty products online will follow. This metric is a key input for Total Addressable Market (TAM) calculations in business plans. |

#### M8.3 — QRIS User-to-Population Penetration Rate
| Attribute | Detail |
|---|---|
| **Formula** | `Number_of_Users_Million / (Population_Millions × Internet_Penetration_Rate)` |
| **Source Columns** | `QRIS_Historical_EN.csv` → `Number_of_Users_Million`; `Population...2025_EN.csv`; `Population Percentage...Internet...2024_EN.csv` |
| **Statistical Rationale** | This is a **saturation metric** bounded between 0 and 1. At national level, it tells you what fraction of potential digital consumers have already adopted QRIS. Use **logistic regression on the time series** to model the adoption S-curve and forecast when penetration will hit 80% (the typical threshold for "mass adoption" in payment technology). |
| **Business Rationale** | If QRIS penetration among internet users is at 30%, there's still 70% headroom—meaning e-commerce growth has a long runway. If it's at 75%, growth will slow and the market shifts from "acquisition" (getting new online buyers) to "share of wallet" (getting existing buyers to spend more per transaction). Each phase requires a fundamentally different marketing strategy. |

---

## Cross-Analysis Integration Matrix

The true analytical power comes from **combining metrics across analyses**. Below is a matrix showing how the 8 analyses interconnect:

| Cross-Analysis | Combination | Insight |
|---|---|---|
| Analysis 1 × Analysis 3 | Match `brand` from ads to `brand_clean` from product data | Does the advertised discount match the actual on-shelf discount? Are brands over-promising? |
| Analysis 2 × Analysis 5 | `price_rank` vs. `rating` per `cross_market_product_id` | Is the cheapest platform also the worst-reviewed? (Cheap price ≠ grey market with quality issues?) |
| Analysis 3 × Analysis 4 | Match `promo_keywords` from ads to `Keyword` from Google Trends | Are brands advertising products that consumers are actually searching for? |
| Analysis 4 × Analysis 5 | Demand-Supply Gap × Weighted Brand Rating | High-demand, low-supply niches with no highly-rated brand = prime opportunity |
| Analysis 1 × Analysis 7 | Average Discount Depth vs. CPI Personal Care Inflation | Are brands absorbing inflation (higher discounts) or passing it through? |
| Analysis 6 × Analysis 3 | `ad_duration_days` vs. engagement rate | Is there a clear "fatigue point" where engagement drops after N days? |
| Analysis 7 × Analysis 8 | GDP per capita vs. QRIS penetration by province | Identifies "affluent but under-digitized" provinces — targets for premium brands expanding digitally |
| Analysis 4 × Analysis 6 | Keyword Momentum vs. ad campaign start dates | Are brands reactive (launching ads after trend peaks) or proactive (launching before)? |

---

## Recommended Execution Order

1. **Start with Analysis 7 & 8 (Macro)** — establishes the market context and TAM
2. **Then Analysis 4 (Trends)** — identifies demand signals and timing
3. **Then Analysis 1 & 2 (Pricing)** — core competitive intelligence
4. **Then Analysis 5 (Brand Health)** — customer validation layer
5. **Then Analysis 3 & 6 (Advertising)** — tactical execution insights
6. **Finally, Cross-Analysis Integration** — strategic synthesis

---

## Statistical Assumptions & Caveats

| Assumption | Risk | Mitigation |
|---|---|---|
| `price_analysis_eligible` flags are reliable | May over/under-include records | Spot-check 50 random records against source URLs |
| Facebook engagement data is complete | Some ads show null for likes/comments/shares | Treat nulls as missing (not zero) in all engagement calculations |
| Google Trends search interest is representative | Sampled by Google; may not reflect all users | Use as relative ranking signal, not absolute volume |
| Bank Indonesia projections (2025) are accurate | These are forward estimates | Flag all 2025 values as projections in output; exclude from regression models |
| `cross_market_product_id` correctly matches same products across platforms | Matching algorithm may have false positives | Filter to `match_score >= 80` and `match_status != SINGLETON` for market comparison analyses |

---

*Document prepared for analytical planning purposes. All metric formulas should be validated against actual data distributions before production deployment.*
