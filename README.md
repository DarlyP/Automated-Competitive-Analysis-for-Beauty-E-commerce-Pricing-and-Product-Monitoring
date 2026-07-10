<div align="center">

# 🏪 Automated Competitive Analysis for Beauty E-commerce
![Hero Banner](assets/hero_banner.png)

### Pricing & Product Monitoring Intelligence — Indonesia Market

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://python.org)
[![Polars](https://img.shields.io/badge/Polars-Data_Pipeline-CD792C?style=for-the-badge&logo=polars&logoColor=white)](https://pola.rs)
[![Plotly](https://img.shields.io/badge/Plotly.js-Dashboard-3F4F75?style=for-the-badge&logo=plotly&logoColor=white)](https://plotly.com/javascript/)
[![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)](LICENSE)

**An end-to-end data pipeline that scrapes, harmonizes, analyzes, and visualizes competitive pricing intelligence across 5 major Indonesian beauty e-commerce platforms — enriched with macro-economic, advertising, and consumer trend signals.**

[Architecture](#-high-level-architecture) · [Pipeline](#-phase-2--data-pipeline) · [Analysis](#-phase-3--business-analysis) · [Dashboard](#-phase-4--visualization--dashboard) · [Getting Started](#-getting-started)

</div>

---

## ✨ Key Highlights

| Metric | Value |
|---|---|
| **Platforms Monitored** | 5 (Beautyhaul · DAN+DAN · Guardian · Sociolla · Watsons) |
| **Raw Records Processed** | ~430 MB across all platforms |
| **Canonical Products** | 29,500+ deduplicated SKUs |
| **Analytical Pillars** | 8 business analyses with 21 output CSVs |
| **Data Sources** | Product catalogs + Facebook Ads + Google Trends + Bank Indonesia + BPS |
| **Visualization Outputs** | 12 premium charts + interactive web dashboard + executive PDF |

---

## 🏗 High-Level Architecture

```mermaid
graph TD
    A["🌐 Phase 1: Data Collection<br/>(Web Scraping)"] --> B["⚙️ Phase 2: Data Pipeline<br/>(ETL & Harmonization)"]
    B --> C["📊 Phase 3: Business Analysis<br/>(8 Analytical Pillars)"]
    C --> D["📈 Phase 4: Visualization<br/>(Charts & Dashboard)"]
    C --> E["📄 Phase 5: Executive Report<br/>(PDF Generation)"]

    style A fill:#7c3aed,stroke:#5b21b6,color:#fff
    style B fill:#2563eb,stroke:#1d4ed8,color:#fff
    style C fill:#0d9488,stroke:#0f766e,color:#fff
    style D fill:#ea580c,stroke:#c2410c,color:#fff
    style E fill:#e11d48,stroke:#be123c,color:#fff
```

---

## 🌐 Phase 1 — Data Collection

### 1.1 Product Catalog Scraping (5 E-commerce Platforms)

Custom scrapers collect full product catalog data from the 5 largest beauty e-commerce platforms in Indonesia:

```mermaid
graph LR
    subgraph "Web Scrapers"
        S1["Beautyhaul Scraper"]
        S2["DAN+DAN Scraper"]
        S3["Guardian Scraper"]
        S4["Sociolla Scraper"]
        S5["Watsons Scraper"]
    end

    S1 --> D1["beautyhaul_dataset.csv<br/>11 MB"]
    S2 --> D2["dandanku_dataset.csv<br/>1.7 MB"]
    S3 --> D3["guardian_dataset.csv<br/>24.5 MB"]
    S4 --> D4["sociolla_dataset.csv<br/>13.5 MB"]
    S5 --> D5["watson_dataset.csv<br/>380 MB"]

    style S1 fill:#7c3aed,stroke:#5b21b6,color:#fff
    style S2 fill:#7c3aed,stroke:#5b21b6,color:#fff
    style S3 fill:#7c3aed,stroke:#5b21b6,color:#fff
    style S4 fill:#7c3aed,stroke:#5b21b6,color:#fff
    style S5 fill:#7c3aed,stroke:#5b21b6,color:#fff
```

| Platform | Output File | Size | Description |
|---|---|---|---|
| Beautyhaul | `beautyhaul_dataset.csv` | 11 MB | Online beauty product catalog |
| DAN+DAN | `dandanku_dataset.csv` | 1.7 MB | Beauty & personal care store catalog |
| Guardian | `guardian_dataset.csv` | 24.5 MB | Health & beauty retail catalog |
| Sociolla | `sociolla_dataset.csv` | 13.5 MB | Largest beauty e-commerce catalog |
| Watsons | `watson_dataset.csv` | 380 MB | Largest pharmacy & beauty catalog |

> [!NOTE]
> Each scraper implements platform-specific logic to handle varying page structures, pagination, and anti-bot protections. Technical documentation for each scraper is available in [`Report/Scrapping/`](Report/Scrapping/).

### 1.2 Supporting Data Sources

In addition to product data, the project collects supplementary datasets from 4 external sources:

| Source | Collection Method | Data Collected |
|---|---|---|
| **Facebook Ad Library** | Automated scraping via Playwright | ~24,368 beauty/skincare ads (creative, engagement, targeting) |
| **Google Trends** | Per-keyword scraping (73 keywords) | Time series, rising queries, top queries for Indonesia skincare market |
| **Bank Indonesia** | Manual download + parsing | E-commerce transactions, QRIS, E-Money, Digital Banking (2012–2025) |
| **BPS (Statistics Indonesia)** | Manual download + parsing | GDP per capita, population, internet penetration, CPI, expenditure by province |

---

## ⚙️ Phase 2 — Data Pipeline

A modular, 7-step ETL pipeline built with **Polars** (LazyFrames for memory-efficient processing of 380MB+ datasets). Orchestrated by [`run_pipeline.py`](Scrapping/Pipeline_Skincare_Data/run_pipeline.py).

```mermaid
graph TD
    subgraph "INPUT"
        RAW["5 Raw CSV Files<br/>(~430 MB total)"]
    end

    subgraph "STEP 1: Platform-Specific Cleaning"
        C1["clean_beautyhaul()"]
        C2["clean_dandanku()"]
        C3["clean_guardian()"]
        C4["clean_sociolla()"]
        C5["clean_watsons()"]
    end

    subgraph "STEP 2: Schema Unification"
        CONCAT["Diagonal Concat<br/>(pl.concat how='diagonal')"]
        RID["Generate Record ID<br/>(MD5 hash)"]
    end

    subgraph "STEP 3: Enrichment & Normalization"
        SIZE["Size & Pack Parsing<br/>(size_parser.py)"]
        TAX["Taxonomy & Brand<br/>Normalization"]
        QUAL["Quality Flags &<br/>Record Quality Score"]
    end

    subgraph "STEP 4: Deduplication & Canonicalization"
        AUDIT["Audit & Deduplicate<br/>Identities"]
        CANON["Filter to<br/>CANONICAL_PRODUCT only"]
    end

    subgraph "STEP 5: Cross-Platform Matching"
        MATCH["Product Matching<br/>(product_matching.py)"]
        ENRICH["Cross-Source Enrichment<br/>(cross_source_lookup.py)"]
    end

    subgraph "STEP 6: Market Metrics"
        TEMP["Temporal Tier &<br/>Eligibility Flags"]
        MARKET["Market Metrics<br/>(min/max/median/gap/index)"]
        PROMO["Promo Type<br/>Mapping"]
    end

    subgraph "STEP 7: Validation & Output"
        SCHEMA["Apply Canonical Schema<br/>(55+ typed columns)"]
        DQ["Data Quality<br/>Validation"]
        MANIFEST["Generate Manifest<br/>& Summary JSON"]
    end

    subgraph "OUTPUT"
        O1["01_raw.csv"]
        O2["02_observations.csv"]
        O3["03_canonical_products.csv"]
        O4["04_analysis_ready.csv"]
        OM["master_market_comparison.csv"]
        OA["30+ audit & review CSVs"]
    end

    RAW --> C1 & C2 & C3 & C4 & C5
    C1 & C2 & C3 & C4 & C5 --> CONCAT
    CONCAT --> RID
    RID --> O1
    RID --> O2
    RID --> SIZE
    SIZE --> TAX
    TAX --> QUAL
    QUAL --> AUDIT
    AUDIT --> CANON
    CANON --> O3
    CANON --> MATCH
    MATCH --> ENRICH
    ENRICH --> TEMP
    TEMP --> MARKET
    MARKET --> PROMO
    PROMO --> SCHEMA
    SCHEMA --> O4
    SCHEMA --> OM
    SCHEMA --> DQ
    DQ --> MANIFEST
    DQ --> OA

    style RAW fill:#1e293b,stroke:#334155,color:#e2e8f0
    style O1 fill:#16a34a,stroke:#15803d,color:#fff
    style O2 fill:#16a34a,stroke:#15803d,color:#fff
    style O3 fill:#16a34a,stroke:#15803d,color:#fff
    style O4 fill:#16a34a,stroke:#15803d,color:#fff
    style OM fill:#16a34a,stroke:#15803d,color:#fff
    style OA fill:#16a34a,stroke:#15803d,color:#fff
```

### Pipeline Steps in Detail

<details>
<summary><b>Step 1 — Platform-Specific Cleaning</b></summary>

Each platform has a dedicated cleaner module in [`src/cleaners/`](Scrapping/Pipeline_Skincare_Data/src/cleaners/):

| Cleaner | Module | Responsibilities |
|---|---|---|
| Beautyhaul | `beautyhaul.py` | Price parsing, promo flag extraction, column mapping to canonical schema |
| DAN+DAN | `dandanku.py` | Price parsing, promo flag extraction, column mapping to canonical schema |
| Guardian | `guardian.py` | Price parsing, promo flag extraction, column mapping to canonical schema |
| Sociolla | `sociolla.py` | Price parsing, promo flag extraction, column mapping to canonical schema |
| Watsons | `watsons.py` + `watsons_canonicalizer.py` | JSON extraction, batch processing, WTCID canonicalization |

</details>

<details>
<summary><b>Step 2 — Schema Unification</b></summary>

- All DataFrames are cast to `pl.Utf8` to prevent type conflicts during concatenation
- Merged using `pl.concat(how="diagonal")` — automatically fills missing columns with null
- Each record receives a unique `record_id` (MD5 hash of `platform|source_product_id`)

</details>

<details>
<summary><b>Step 3 — Enrichment & Normalization</b></summary>

- **Size Parsing** (`size_parser.py`): Extracts size value, unit, pack count, net content from product names
- **Brand Normalization** (`text_normalization.py`): Alias mapping, name cleaning, core name extraction
- **Taxonomy Mapping** (`taxonomy.py`): 3-level hierarchical category mapping (L1/L2/L3) with confidence scoring
- **Quality Scoring**: Record quality score (0–100) based on completeness of price, identity, category, and size data

</details>

<details>
<summary><b>Step 4 — Deduplication & Canonicalization</b></summary>

- Product identity auditing: identifies non-product fragments, duplicates, and variant merging
- State machine with 4 states: `CANONICAL_PRODUCT` · `MERGED_TO_PARENT` · `DETERMINISTIC_NON_PRODUCT` · `EXACT_DUPLICATE`
- Only `CANONICAL_PRODUCT` records pass through to the next stage

</details>

<details>
<summary><b>Step 5 — Cross-Platform Matching</b></summary>

- **Product Matching** (`product_matching.py`): Deterministic hash-based matching on `brand + core_name + size` to generate `cross_market_product_id`
- **Cross-Source Enrichment** (`cross_source_lookup.py`): Fills missing data fields using information from other platforms

</details>

<details>
<summary><b>Step 6 — Market Metrics & Eligibility</b></summary>

- **Temporal Tier & Eligibility Flags** (`harmonize.py`): Determines whether a record qualifies for specific analyses
- **Market Metrics** (`market_metrics.py`): Computes `market_min_price`, `market_max_price`, `market_median_price`, `price_gap_to_market_min`, `price_index_vs_market_median`
- **Promo Type Mapping**: Classifies promotion mechanisms (PERCENT_DISCOUNT, BUY_X_GET_Y, BUNDLE, CASHBACK, etc.)

</details>

<details>
<summary><b>Step 7 — Validation & Output</b></summary>

- **Canonical Schema** (`schema.py`): Enforces 55+ strictly-typed columns
- **Data Quality Validation**: Integrity, completeness, and consistency checks
- **Manifest JSON**: Output manifest with SHA-256 hashes for every generated file

</details>

### Pipeline Output (Staged CSVs)

| Stage | File | Description | Size |
|---|---|---|---|
| Stage 1 | `01_raw.csv` | Raw concatenation of all platforms | ~479 MB |
| Stage 2 | `02_observations.csv` | After platform-specific cleaning | ~223 MB |
| Stage 3 | `03_canonical_products.csv` | After deduplication & canonicalization | ~54 MB |
| Stage 4 | `04_analysis_ready.csv` | Final: enriched, scored, eligibility-flagged | ~43 MB |
| Final | `master_market_comparison.csv` | Identical to `04_analysis_ready.csv` | ~43 MB |

---

## 📊 Phase 3 — Business Analysis

Eight analytical pillars executed via [`run_analysis.py`](run_analysis.py), powered by **Pandas**, **SciPy**, and **Scikit-learn**.

```mermaid
graph TD
    subgraph "INPUT DATA"
        SK["04_analysis_ready.csv<br/>(Skincare Products)"]
        FB["final_merged_cleaned_ads.csv<br/>(Facebook Ads)"]
        GT["Google Trends Data<br/>(3 files)"]
        BI["Bank Indonesia Data<br/>(5 files)"]
        BPS["BPS Statistics<br/>(6 files)"]
    end

    subgraph "8 ANALYTICAL PILLARS"
        A1["A1: Pricing & Promotional<br/>Strategy Effectiveness"]
        A2["A2: Cross-Platform Price<br/>Parity & Channel Strategy"]
        A3["A3: Advertising Creative<br/>& Engagement ROI"]
        A4["A4: Trend Forecasting vs<br/>Market Saturation"]
        A5["A5: Brand Health &<br/>Customer Satisfaction"]
        A6["A6: Ad Campaign<br/>Lifecycle & Fatigue"]
        A7["A7: Macro-Economic Impact<br/>on Beauty Spend"]
        A8["A8: Digital Payment<br/>Infrastructure & Readiness"]
    end

    subgraph "OUTPUT"
        CSV["21 Analysis CSV Files"]
        RPT["analysis_report.md"]
    end

    SK --> A1 & A2 & A4 & A5
    FB --> A3 & A6
    GT --> A4
    BI --> A7 & A8
    BPS --> A7

    A1 & A2 & A3 & A4 & A5 & A6 & A7 & A8 --> CSV
    A1 & A2 & A3 & A4 & A5 & A6 & A7 & A8 --> RPT

    style SK fill:#2563eb,stroke:#1d4ed8,color:#fff
    style FB fill:#7c3aed,stroke:#5b21b6,color:#fff
    style GT fill:#0d9488,stroke:#0f766e,color:#fff
    style BI fill:#ea580c,stroke:#c2410c,color:#fff
    style BPS fill:#e11d48,stroke:#be123c,color:#fff
```

### The 8 Analytical Pillars

| # | Analysis Pillar | Primary Input | Output CSVs | Key Metrics |
|---|---|---|---|---|
| **A1** | Pricing & Promotional Strategy | Skincare data | `A1_brand_discount_depth.csv`, `A1_brand_promo_participation.csv`, `A1_promo_type_by_brand.csv`, `A1_promo_type_summary.csv` | Avg discount depth, promo participation rate, promo mechanic distribution |
| **A2** | Cross-Platform Price Parity | Skincare data | `A2_platform_cheapest_wins.csv`, `A2_platform_price_gap.csv`, `A2_product_price_dispersion.csv` | Cheapest-win rate, cross-platform price gap, price dispersion index |
| **A3** | Advertising Creative & Engagement | Facebook Ads | `A3_engagement_by_media_type.csv`, `A3_engagement_by_promo_type.csv`, `A3_tfidf_keywords.csv` | Engagement by media type, TF-IDF keyword extraction |
| **A4** | Trend Forecasting vs. Saturation | Skincare + Google Trends | `A4_demand_supply_gap.csv`, `A4_keyword_momentum.csv`, `A4_category_saturation.csv` | Demand-supply gap, keyword momentum score, HHI concentration index |
| **A5** | Brand Health & Satisfaction | Skincare data | `A5_brand_health.csv` | Rating, review count, price positioning, composite brand health score |
| **A6** | Ad Campaign Lifecycle & Fatigue | Facebook Ads | `A6_ad_lifespan_by_store.csv`, `A6_creative_volume_by_store.csv`, `A6_media_format_distribution.csv` | Avg ad lifespan, creative refresh rate, media format mix |
| **A7** | Macro-Economic Impact | Bank Indonesia + BPS | `A7_provincial_market_readiness.csv` | Provincial market readiness score (GDP × internet penetration × population) |
| **A8** | Digital Payment Infrastructure | Bank Indonesia | `A8_qris_growth.csv`, `A8_emoney_growth.csv`, `A8_payment_to_commerce_ratio.csv` | QRIS growth rate, e-money penetration, payment-to-commerce ratio |

---

## 📈 Phase 4 — Visualization & Dashboard

### 4.1 Chart Generation (Matplotlib)

Generated by [`generate_executive_report.py`](generate_executive_report.py) — 12 publication-quality dark-themed charts:

| # | Chart | File |
|---|---|---|
| 01 | Top Brands by Discount Depth | `charts/01_discount_depth.png` |
| 02 | Promo Mechanics Distribution | `charts/02_promo_mechanics.png` |
| 03 | Demand-Supply Gap Analysis | `charts/03_demand_supply.png` |
| 04 | Keyword Momentum Heatmap | `charts/04_keyword_momentum.png` |
| 05 | Brand Health Scorecard | `charts/05_brand_health.png` |
| 06 | Category Saturation (HHI Index) | `charts/06_category_saturation.png` |
| 07 | Ad Creative Volume by Store | `charts/07_ad_creative.png` |
| 08 | E-commerce Growth Trajectory | `charts/08_ecommerce_growth.png` |
| 09 | QRIS Adoption Growth | `charts/09_qris_growth.png` |
| 10 | E-Money Transaction Growth | `charts/10_emoney_growth.png` |
| 11 | Payment-to-Commerce Ratio | `charts/11_payment_ratio.png` |
| 12 | Provincial Market Readiness Map | `charts/12_provincial.png` |

### 4.2 Interactive Dashboard (Plotly.js + D3.js)

A glassmorphism-styled web dashboard with storytelling panels and interactive charts:

| File | Description |
|---|---|
| [`dashboard/index.html`](dashboard/index.html) | Page structure with glassmorphism glass-panel design |
| [`dashboard/style.css`](dashboard/style.css) | Premium dark mode styling with animated glow effects |
| [`dashboard/app.js`](dashboard/app.js) | Interactive visualizations for all 8 analysis sections |

Each section includes a **Key Insight & Recommendation** storytelling panel alongside interactive Plotly.js charts.

---

## 📄 Phase 5 — Executive Report (PDF)

Generated by [`generate_executive_report.py`](generate_executive_report.py) using **ReportLab**.

```mermaid
graph LR
    subgraph "INPUT"
        AO["21 Analysis CSVs"]
        CH["12 Chart PNGs"]
    end

    subgraph "GENERATOR"
        GEN["generate_executive_report.py<br/>(ReportLab + Matplotlib)"]
    end

    subgraph "OUTPUT"
        PDF["Executive_Insights_Report.pdf"]
    end

    AO --> GEN
    CH --> GEN
    GEN --> PDF

    style GEN fill:#e11d48,stroke:#be123c,color:#fff
    style PDF fill:#16a34a,stroke:#15803d,color:#fff
```

Produces a multi-page, storytelling-driven PDF with rich data visualizations, narrative insights, and actionable strategic recommendations.

---

## 🔄 End-to-End Summary

```mermaid
flowchart TB
    subgraph "1️⃣ COLLECT"
        direction TB
        W1["Scrape 5 E-commerce<br/>Platforms"]
        W2["Scrape Facebook<br/>Ad Library"]
        W3["Scrape Google<br/>Trends (73 keywords)"]
        W4["Download Bank Indonesia<br/>& BPS Statistics"]
    end

    subgraph "2️⃣ TRANSFORM"
        direction TB
        P1["Clean per-platform<br/>(5 cleaners)"]
        P2["Unify Schema<br/>(55+ columns)"]
        P3["Normalize Brands<br/>& Taxonomy"]
        P4["Deduplicate &<br/>Canonicalize"]
        P5["Cross-Platform<br/>Product Matching"]
        P6["Calculate Market<br/>Metrics & Eligibility"]
        P7["Data Quality<br/>Validation"]
    end

    subgraph "3️⃣ ANALYZE"
        direction TB
        AN["8 Business Analysis<br/>Pillars"]
        OUT["21 Analysis CSVs +<br/>analysis_report.md"]
    end

    subgraph "4️⃣ PRESENT"
        direction TB
        VIZ["12 Premium Charts<br/>(Matplotlib)"]
        DASH["Interactive Dashboard<br/>(Plotly.js + D3)"]
        PDF["Executive PDF<br/>(ReportLab)"]
    end

    W1 --> P1
    P1 --> P2 --> P3 --> P4 --> P5 --> P6 --> P7
    W2 & W3 & W4 --> AN
    P7 --> AN
    AN --> OUT
    OUT --> VIZ
    VIZ --> DASH
    VIZ --> PDF

    style W1 fill:#7c3aed,stroke:#5b21b6,color:#fff
    style W2 fill:#7c3aed,stroke:#5b21b6,color:#fff
    style W3 fill:#7c3aed,stroke:#5b21b6,color:#fff
    style W4 fill:#7c3aed,stroke:#5b21b6,color:#fff
    style AN fill:#0d9488,stroke:#0f766e,color:#fff
    style DASH fill:#ea580c,stroke:#c2410c,color:#fff
    style PDF fill:#e11d48,stroke:#be123c,color:#fff
```

---

## 🛠 Tech Stack

| Layer | Technologies |
|---|---|
| **Web Scraping** | Python · Playwright · Selenium · Requests · BeautifulSoup |
| **Data Pipeline** | Python · **Polars** (LazyFrames for 380MB+ datasets) |
| **Analysis Engine** | Python · **Pandas** · **SciPy** · **Scikit-learn** (TF-IDF) |
| **Chart Generation** | **Matplotlib** (dark-themed premium styling) |
| **Interactive Dashboard** | **HTML / CSS / JS** · **Plotly.js** · **D3.js** (glassmorphism UI) |
| **PDF Report** | **ReportLab** (multi-page storytelling layout) |
| **Quality Assurance** | Pytest · Data validation scripts · Idempotency checks · SHA-256 manifest |

---

## 🚀 Getting Started

### Prerequisites

- Python 3.11+
- pip or uv package manager

### Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/beauty-ecommerce-competitive-analysis.git
cd beauty-ecommerce-competitive-analysis

# Install pipeline dependencies
pip install -r Scrapping/Pipeline_Skincare_Data/requirements.txt

# Install analysis dependencies
pip install pandas scipy scikit-learn matplotlib reportlab
```

### Running the Pipeline

```bash
# Step 1: Run the data harmonization pipeline
cd Scrapping/Pipeline_Skincare_Data
python run_pipeline.py

# Step 2: Run the 8 business analyses
cd ../..
python run_analysis.py

# Step 3: Generate the executive PDF report
python generate_executive_report.py

# Step 4: Open the interactive dashboard
# Open dashboard/index.html in your browser
```

---

## 📁 Project Structure

```
📁 Project Root
│
├── 📁 assets/                              # Static assets
│   └── 📁 charts/                          # 12 generated chart PNGs
│
├── 📁 dashboard/                           # Phase 4 — Interactive Dashboard
│   ├── index.html                          # Glassmorphism dashboard layout
│   ├── style.css                           # Dark mode + glow effects
│   └── app.js                              # Plotly.js + D3 visualizations
│
├── 📁 data/                                # Data layer
│   └── 📁 external/                        # Supporting macro & external data
│       ├── 📁 Bank Indonesia/              # Macro-economic statistics
│       ├── 📁 BPS/                         # BPS statistics & CPI data
│       ├── 📁 Facebook/                    # Ad Library scraper & config
│       └── 📁 Google Trends/               # 73 keyword trend data
│
├── 📁 docs/                                # Documentation & Reports
│   ├── 📁 Markdown/                        # Analysis frameworks
│   │   ├── analysis_framework_and_metrics.md
│   │   └── analysis_report.md
│   ├── 📁 Scrapping/                       # Technical scraper reports (PDF)
│   └── 📄 Executive_Insights_Report_v2.pdf # Final executive report
│
├── 📁 scrapers/                            # Phase 1 — Data Collection
│   ├── 📦 Beautyhaul_Scrapping.zip         # Beautyhaul scraper source
│   ├── 📦 Dandanku_Scrapping.zip           # DAN+DAN scraper source
│   ├── 📦 Guardian_Scrapping.zip           # Guardian scraper source
│   ├── 📦 Sociolla_Scrapping.zip           # Sociolla scraper source
│   ├── 📦 Watson_Scrapping.zip             # Watsons scraper source
│   └── 📦 Female_Daily_Scrapping.zip       # Female Daily scraper source
│
├── 📁 src/                                 # Source code
│   └── 📁 pipeline/                        # Phase 2 — Data Pipeline
│       ├── run_pipeline.py                 # Pipeline entry point
│       ├── run_all.ps1                     # PowerShell runner
│       ├── requirements.txt                # Pipeline dependencies
│       ├── 📁 src/                         # Core ETL logic (cleaners, matching)
│       ├── 📁 data/                        # Raw input CSVs (gitignored)
│       ├── 📁 docs/                        # Data dictionary & docs
│       ├── 📁 tests/                       # Pytest test suite
│       └── 📁 scripts/                     # Utility & validation scripts
│
├── 🐍 run_analysis.py                      # Phase 3 — Analysis engine
├── 🐍 generate_executive_report.py         # Phase 5 — PDF & chart generator
├── 📄 README.md                            # Project documentation
└── 📄 .gitignore                           # Git ignore rules
```

> [!NOTE]
> Large data files (~430MB raw CSVs and pipeline outputs) are excluded via `.gitignore`. Run the pipeline to regenerate them locally.

---

## 📝 License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.

---

