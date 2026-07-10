# Beauty E-commerce Competitive Analysis Report

**Generated:** 2026-07-07 13:52

**Data Sources:** Skincare Products (29,576 records), Facebook Ads (4,177 records), Google Trends (3,719 time-series points), Bank Indonesia (5 datasets), BPS (6 datasets)


---

## Analysis 1 — Pricing & Promotional Strategy Effectiveness


### M1.1 — Average Discount Depth per Brand (Top 20)
*Brands with the deepest average discounts — higher values indicate aggressive price-cutting strategies.*

| brand_clean   |   avg_discount_pct |   median_discount_pct |   std_discount_pct |   min_discount_pct |   max_discount_pct |   sku_count |
|:--------------|-------------------:|----------------------:|-------------------:|-------------------:|-------------------:|------------:|
| Nutrimore     |              88.97 |                 88.97 |             nan    |              88.97 |              88.97 |           1 |
| Ootd          |              80    |                 80    |               0    |              80    |              80    |           6 |
| Notseeback    |              78    |                 78    |              12.73 |              69    |              87    |           2 |
| Zigtag        |              74    |                 74    |              19.8  |              60    |              88    |           2 |
| Dr Bio        |              71    |                 71    |               2.83 |              69    |              73    |           2 |
| 9Wishes       |              68.66 |                 67.99 |               3.05 |              66    |              71.99 |           3 |
| Freeman       |              61.94 |                 61.98 |               0.06 |              61.76 |              61.98 |          31 |
| Nourish Skin  |              60.38 |                 60.38 |             nan    |              60.38 |              60.38 |           1 |
| Noble         |              58.33 |                 58.33 |             nan    |              58.33 |              58.33 |           1 |
| Plossa        |              57.16 |                 57.16 |              21.3  |              42.11 |              72.22 |           2 |
| Qvs           |              56.74 |                 62.04 |               9.41 |              33.52 |              62.08 |          19 |
| Lifefun       |              53    |                 53    |             nan    |              53    |              53    |           1 |
| Eco Tools     |              52.64 |                 52.64 |              27.04 |              33.52 |              71.75 |           2 |
| Vidoran       |              51.06 |                 51.06 |             nan    |              51.06 |              51.06 |           1 |
| Happy Mask    |              50.81 |                 50.81 |               0.08 |              50.75 |              50.88 |           4 |
| Original      |              50.57 |                 50.57 |               0    |              50.57 |              50.57 |           2 |
| Yadah         |              50.21 |                 50    |               0.34 |              50    |              50.7  |          10 |
| Mederma       |              50.13 |                 50.13 |             nan    |              50.13 |              50.13 |           1 |
| Beauty Buffet |              50.1  |                 50.1  |             nan    |              50.1  |              50.1  |           1 |
| Amuse         |              50.07 |                 50.06 |               0.02 |              50.06 |              50.11 |          10 |


### M1.2 — Promo Participation Rate (Top 20)
*Percentage of each brand's eligible catalog currently on promotion.*

| brand_clean        |   total_skus |   promo_skus |   promo_participation_rate |
|:-------------------|-------------:|-------------:|---------------------------:|
| Adidas             |           17 |           17 |                        100 |
| Étre Parfums       |            1 |            1 |                        100 |
| &Honey             |            6 |            6 |                        100 |
| Aeris              |            6 |            6 |                        100 |
| 9Wishes            |            3 |            3 |                        100 |
| Aeris Beaute       |           37 |           37 |                        100 |
| About Me           |            4 |            4 |                        100 |
| Yukazan            |            4 |            4 |                        100 |
| Zigtag             |            2 |            2 |                        100 |
| Water 360          |            2 |            2 |                        100 |
| Amuse              |           10 |           10 |                        100 |
| And Honey          |            8 |            8 |                        100 |
| Anua               |           20 |           20 |                        100 |
| Wonderlux          |           17 |           17 |                        100 |
| Watsons            |          107 |          107 |                        100 |
| Watsons Collection |           31 |           31 |                        100 |
| Welmove            |            1 |            1 |                        100 |
| Wet Brush          |            2 |            2 |                        100 |
| Whisper            |            1 |            1 |                        100 |
| White Garden       |            1 |            1 |                        100 |


### M1.3 — Promo Mechanic Distribution (Overall)
*Which promotional mechanics are most commonly used across the market.*

| promo_type                  |   total_records |   unique_brands |   avg_discount |
|:----------------------------|----------------:|----------------:|---------------:|
| PRICE_REDUCTION_UNSPECIFIED |            6312 |             515 |          23.52 |
| PERCENT_DISCOUNT            |            2688 |             263 |          25.91 |
| PRICE_DISCOUNT              |             262 |              66 |          28.27 |


### Key Findings — Analysis 1
- **Total brands with active promotions:** 636
- **Market-wide average discount depth:** 24.3%
- **Market-wide median discount depth:** 22.9%
- **Most aggressive brand:** Nutrimore at 89.0% average discount
- **Most common promo type:** PRICE_REDUCTION_UNSPECIFIED (6312 records)


---

## Analysis 2 — Cross-Platform Price Parity & Channel Strategy


### M2.1 — Products with Highest Price Dispersion Across Platforms (Top 20)
*CV% > 15% indicates severe channel conflict.*

| cross_market_product_id   |   mean_price |   std_price |   min_price |   max_price |   platform_count | platforms         |   cv_percent |
|:--------------------------|-------------:|------------:|------------:|------------:|-----------------:|:------------------|-------------:|
| 65127868a13c2d1a          |       106300 |   42850.7   |       76000 |      136600 |                2 | DANDAN | GUARDIAN |        40.31 |
| 541dbc8a8b5be826          |         8750 |    2474.87  |        7000 |       10500 |                2 | DANDAN | GUARDIAN |        28.28 |
| 56cbb603156f9ea4          |         9000 |    2121.32  |        7500 |       10500 |                2 | DANDAN | GUARDIAN |        23.57 |
| 125fd61fb7921a4b          |        66000 |   12727.9   |       57000 |       75000 |                2 | DANDAN | GUARDIAN |        19.28 |
| 2bb7c78596ae1279          |        54400 |    9050.97  |       48000 |       60800 |                2 | DANDAN | GUARDIAN |        16.64 |
| 9a04d4984d1a303b          |        37800 |    4525.48  |       34600 |       41000 |                2 | DANDAN | GUARDIAN |        11.97 |
| ce750420db5c3e2a          |        49450 |    5727.56  |       45400 |       53500 |                2 | DANDAN | GUARDIAN |        11.58 |
| 2f31817233bf2614          |        40000 |    3535.53  |       37500 |       42500 |                2 | DANDAN | GUARDIAN |         8.84 |
| d4fc20544f0937bf          |        31250 |    2474.87  |       29500 |       33000 |                2 | DANDAN | GUARDIAN |         7.92 |
| f14ef0f8a4bab2de          |        31500 |    1414.21  |       30500 |       32500 |                2 | DANDAN | GUARDIAN |         4.49 |
| e4af39b7637119de          |        89650 |     919.239 |       89000 |       90300 |                2 | DANDAN | GUARDIAN |         1.03 |


### M2.2 — Platform Cheapest Win Rate
*Which platform most frequently offers the lowest price.*

| platform   |   total_comparisons |   cheapest_wins |   win_rate_pct |
|:-----------|--------------------:|----------------:|---------------:|
| GUARDIAN   |                  11 |               7 |        63.6364 |
| DANDAN     |                  11 |               4 |        36.3636 |


### M2.3 — Price Gap to Market Minimum by Platform
*How much each platform charges above the cheapest available price (IDR).*

| platform   |   mean_gap_idr |   median_gap_idr |   p25_gap |   p75_gap |   max_gap |   record_count |
|:-----------|---------------:|-----------------:|----------:|----------:|----------:|---------------:|
| GUARDIAN   |           5375 |             5700 |      4250 |      6825 |      8100 |              4 |
| DANDAN     |          14671 |             3500 |      3250 |     15400 |     60600 |              7 |


### Key Findings — Analysis 2
- **Total products in dataset:** 29,546
- **Platforms represented:** WATSONS, DANDAN, GUARDIAN, BEAUTYHAUL, SOCIOLLA
- **Products on 2+ platforms:** 30


---

## Analysis 3 — Advertising Creative & Engagement ROI


### M3.1b — Engagement by Media Format
*Comparing average engagement across video, carousel, image, and unknown formats.*

| media_type   |   ad_count |   mean_likes |   mean_comments |   mean_shares |   mean_engagement |
|:-------------|-----------:|-------------:|----------------:|--------------:|------------------:|
| carousel     |        462 |          nan |             nan |           nan |                 0 |
| unknown      |       2373 |          nan |             nan |           nan |                 0 |
| video        |       1342 |          nan |             nan |           nan |                 0 |


### M3.3 — Top Discriminative Keywords in High-Engagement Ads (TF-IDF)
*Keywords most distinctive to high-engagement ads vs. low-engagement ads.*

| keyword   |   tfidf_top_ads |   tfidf_bottom_ads |   difference |
|:----------|----------------:|-------------------:|-------------:|
| 00        |          0.2016 |             0.2016 |            0 |
| 00 00     |          0.0916 |             0.0916 |            0 |
| 000       |          0.0421 |             0.0421 |            0 |
| 2026      |          0.0236 |             0.0236 |            0 |
| 50        |          0.0351 |             0.0351 |            0 |
| after     |          0.0678 |             0.0678 |            0 |
| ago       |          0.0406 |             0.0406 |            0 |
| akun      |          0.0245 |             0.0245 |            0 |
| all       |          0.0509 |             0.0509 |            0 |
| amanda    |          0.0547 |             0.0547 |            0 |
| an        |          0.0545 |             0.0545 |            0 |
| another   |          0.0458 |             0.0458 |            0 |
| anti      |          0.0332 |             0.0332 |            0 |
| as        |          0.0355 |             0.0355 |            0 |
| asked     |          0.0263 |             0.0263 |            0 |
| at        |          0.1419 |             0.1419 |            0 |
| at me     |          0.0464 |             0.0464 |            0 |
| atau      |          0.0324 |             0.0324 |            0 |
| back      |          0.0694 |             0.0694 |            0 |
| bantu     |          0.0288 |             0.0288 |            0 |
| banyak    |          0.0344 |             0.0344 |            0 |
| be        |          0.0521 |             0.0521 |            0 |
| beauty    |          0.0297 |             0.0297 |            0 |
| bed       |          0.0271 |             0.0271 |            0 |
| been      |          0.028  |             0.028  |            0 |


### M3.3b — Engagement by Promo Type
| promo_type    |   ad_count |   mean_engagement |   mean_discount |
|:--------------|-----------:|------------------:|----------------:|
| bogo          |          4 |                 0 |           70    |
| bundle        |         33 |                 0 |           56.24 |
| cashback      |         45 |                 0 |           39.43 |
| discount      |        784 |                 0 |           50.16 |
| flash_sale    |         70 |                 0 |           48.26 |
| free_shipping |        196 |                 0 |           43.05 |


### Key Findings — Analysis 3
- **Total ads analyzed:** 4,177
- **Ads with measurable engagement:** 0
- **Unique advertisers (store_name):** 6
- **Most common media type:** unknown


---

## Analysis 4 — Trend Forecasting vs. Market Saturation


### M4.2 — Keyword Momentum (Search Trend Velocity)
*Weekly slope of search interest via linear regression. Positive = growing demand.*

| keyword                     |   data_points |   mean_interest |   latest_interest |   slope_per_week |   r_squared |   p_value | trend_direction   |
|:----------------------------|--------------:|----------------:|------------------:|-----------------:|------------:|----------:|:------------------|
| Sunscreen Oily Skin         |            53 |         45.5283 |                41 |           1.0814 |      0.3488 |    0      | ↑ Rising          |
| Azelaic Acid                |            53 |         66.0755 |                99 |           0.8895 |      0.7102 |    0      | ↑ Rising          |
| Glowing Skin                |            52 |         65.6923 |                72 |           0.8191 |      0.4755 |    0      | ↑ Rising          |
| Peptide                     |            53 |         48.566  |                44 |           0.7869 |      0.4618 |    0      | ↑ Rising          |
| Brightening Serum           |            52 |         36.2692 |                64 |           0.6997 |      0.1723 |    0.0022 | ↑ Rising          |
| Dull Skin                   |            52 |         68.2115 |               100 |           0.626  |      0.6369 |    0      | ↑ Rising          |
| Skincare For Sensitive Skin |            53 |         53.1321 |                73 |           0.613  |      0.2104 |    0.0006 | ↑ Rising          |
| Hair Serum                  |            52 |         68.4038 |                71 |           0.6092 |      0.4245 |    0      | ↑ Rising          |
| Conditioner                 |            52 |         61.5385 |                73 |           0.5852 |      0.488  |    0      | ↑ Rising          |
| Acne Serum                  |            52 |         64.3077 |                88 |           0.563  |      0.4777 |    0      | ↑ Rising          |
| Hair Mask                   |            52 |         71.8846 |                82 |           0.5427 |      0.5278 |    0      | ↑ Rising          |
| Moisturizer Barrier         |            52 |         73      |               100 |           0.5125 |      0.3595 |    0      | ↑ Rising          |
| Acne Spot                   |            52 |         75.8654 |                84 |           0.5115 |      0.4348 |    0      | ↑ Rising          |
| Salicylic Acid              |            52 |         75.8654 |                84 |           0.5115 |      0.4348 |    0      | ↑ Rising          |
| Moisturizer For Oily Skin   |            53 |         66.8113 |                79 |           0.4881 |      0.3884 |    0      | ↑ Rising          |
| Scarlett                    |            53 |         78.0755 |                80 |           0.4823 |      0.4833 |    0      | ↑ Rising          |
| Foundation                  |            52 |         59.3269 |                57 |           0.4723 |      0.3092 |    0      | ↑ Rising          |
| Long-Lasting Perfume        |            52 |         75.8846 |                80 |           0.4568 |      0.4992 |    0      | ↑ Rising          |
| Sensitive Skin              |            52 |         74.9808 |                93 |           0.4545 |      0.483  |    0      | ↑ Rising          |
| Body Scrub                  |            52 |         67.1346 |                79 |           0.4498 |      0.4466 |    0      | ↑ Rising          |
| Acne                        |            52 |         80.5385 |                92 |           0.4259 |      0.5054 |    0      | ↑ Rising          |
| Acne Skincare               |            52 |         67.4615 |                85 |           0.4064 |      0.2579 |    0.0001 | ↑ Rising          |
| Long-Lasting Lip Tint       |            53 |          3.717  |                40 |           0.3957 |      0.1376 |    0.0063 | ↑ Rising          |
| Shampoo                     |            52 |         72.75   |                73 |           0.3817 |      0.2655 |    0.0001 | ↑ Rising          |
| Bakuchiol                   |            53 |         54.8491 |                47 |           0.3667 |      0.1224 |    0.0102 | ↑ Rising          |
| Body Serum                  |            52 |         75.7885 |                91 |           0.3628 |      0.4629 |    0      | ↑ Rising          |
| Concealer                   |            52 |         52.8846 |                47 |           0.3573 |      0.2249 |    0.0004 | ↑ Rising          |
| Body Lotion                 |            52 |         75.3654 |                86 |           0.3473 |      0.3457 |    0      | ↑ Rising          |
| Eau De Parfum               |            52 |         56.75   |                53 |           0.3398 |      0.1564 |    0.0037 | ↑ Rising          |
| Deodorant                   |            52 |         76.25   |                90 |           0.3192 |      0.322  |    0      | ↑ Rising          |


### M4.1 — Demand-Supply Gap Index
*Higher ratio = consumer demand outpacing product supply (market opportunity).*

| keyword               |   avg_search_interest |   matching_sku_count |   demand_supply_ratio | interpretation               |
|:----------------------|----------------------:|---------------------:|----------------------:|:-----------------------------|
| Face Sunscreen        |                  68.2 |                    1 |                68.25  | 🟢 Underserved (opportunity) |
| Acne Skincare         |                  67.5 |                    1 |                67.462 | 🟢 Underserved (opportunity) |
| Dark Spots            |                  82.8 |                    3 |                27.59  | 🟢 Underserved (opportunity) |
| Kids Sunscreen        |                  70.3 |                    3 |                23.434 | 🟢 Underserved (opportunity) |
| Anti-Aging Serum      |                  65.6 |                    3 |                21.872 | 🟢 Underserved (opportunity) |
| Glowing Skin          |                  65.7 |                    4 |                16.423 | 🟢 Underserved (opportunity) |
| Whitening Body Lotion |                  14.2 |                    3 |                 4.717 | 🟡 Balanced                  |
| Anti-Aging            |                  76.6 |                   24 |                 3.191 | 🟡 Balanced                  |
| Centella Asiatica     |                  76.5 |                   26 |                 2.942 | 🟡 Balanced                  |
| Vitamin C Serum       |                  46.3 |                   16 |                 2.894 | 🟡 Balanced                  |
| Dry Skin              |                  75.2 |                   33 |                 2.28  | 🟡 Balanced                  |
| Bakuchiol             |                  54.8 |                   30 |                 1.828 | 🟡 Balanced                  |
| Hand Cream            |                  44.4 |                   28 |                 1.585 | 🟡 Balanced                  |
| Acne Serum            |                  64.3 |                   45 |                 1.429 | 🟡 Balanced                  |
| Hair Tonic            |                  79.9 |                   56 |                 1.427 | 🟡 Balanced                  |
| Acne Spot             |                  75.9 |                   54 |                 1.405 | 🟡 Balanced                  |
| Face Serum            |                  74.6 |                   55 |                 1.356 | 🟡 Balanced                  |
| Whitelab              |                  65.6 |                   50 |                 1.312 | 🟡 Balanced                  |
| Hair Serum            |                  68.4 |                   54 |                 1.267 | 🟡 Balanced                  |
| Skincare              |                  79.5 |                   70 |                 1.136 | 🟡 Balanced                  |
| Skin Barrier          |                  77.4 |                   73 |                 1.06  | 🟡 Balanced                  |
| Sensitive Skin        |                  75   |                   74 |                 1.013 | 🟡 Balanced                  |
| Body Scrub            |                  67.1 |                   73 |                 0.92  | 🔴 Oversaturated             |
| Body Mist             |                  70.9 |                   77 |                 0.92  | 🔴 Oversaturated             |
| Scarlett              |                  78.1 |                  100 |                 0.781 | 🔴 Oversaturated             |
| The Originote         |                  74.4 |                   98 |                 0.76  | 🔴 Oversaturated             |
| Hyaluronic Acid       |                  69.3 |                   92 |                 0.753 | 🔴 Oversaturated             |
| Avoskin               |                  64.5 |                   98 |                 0.658 | 🔴 Oversaturated             |
| Hair Mask             |                  71.9 |                  113 |                 0.636 | 🔴 Oversaturated             |
| Salicylic Acid        |                  75.9 |                  130 |                 0.584 | 🔴 Oversaturated             |


### M4.3 — Category Saturation Index
*Number of competing brands per skincare keyword.*

| keyword           |   matching_products |   competing_brands |
|:------------------|--------------------:|-------------------:|
| Acne              |                 941 |                143 |
| Shampoo           |                 933 |                132 |
| Moisturizer       |                 434 |                 99 |
| Cushion           |                1122 |                 87 |
| Vitamin C         |                 254 |                 82 |
| Foundation        |                 777 |                 75 |
| Conditioner       |                 318 |                 72 |
| Body Lotion       |                 338 |                 69 |
| Niacinamide       |                 327 |                 65 |
| Mascara           |                 280 |                 64 |
| Concealer         |                 251 |                 54 |
| Eau De Parfum     |                 367 |                 51 |
| Retinol           |                 193 |                 50 |
| Ceramide          |                 208 |                 49 |
| Peptide           |                 154 |                 44 |
| Facial Wash       |                 138 |                 44 |
| Lip Tint          |                 351 |                 40 |
| Hair Mask         |                 113 |                 33 |
| Salicylic Acid    |                 130 |                 32 |
| Brightening Serum |                  66 |                 30 |
| Skin Barrier      |                  73 |                 28 |
| Body Serum        |                 211 |                 26 |
| Deodorant         |                 247 |                 25 |
| Hair Serum        |                  54 |                 22 |
| Hyaluronic Acid   |                  92 |                 22 |


### Breakout & Rising Search Queries
*From Google Trends rising searches — 'Breakout' indicates explosive new interest.*

| Related Query                                                                         |   Search Interest | Increase Percent   | Keyword      |
|:--------------------------------------------------------------------------------------|------------------:|:-------------------|:-------------|
| skinflair                                                                             |                43 | Breakout           | Acne Spot    |
| apakah nama program milik avoskin yang menerima pengembalian kemasan setiap bulannya? |                 1 | Breakout           | Avoskin      |
| produk apakah yang diluncurkan avoskin pada bulan juni 2025?                          |                 1 | Breakout           | Avoskin      |
| azelaic acid cream 10%                                                                |                 7 | Breakout           | Azelaic Acid |
| the ordinary azelaic acid suspension 10                                               |                 6 | Breakout           | Azelaic Acid |
| skin1004 azelaic acid                                                                 |                 6 | Breakout           | Azelaic Acid |
| anua azelaic acid 10 hyaluron redness soothing serum                                  |                 4 | Breakout           | Azelaic Acid |
| niaclear                                                                              |                 4 | Breakout           | Azelaic Acid |
| paula's choice 10% azelaic acid booster                                               |                 3 | Breakout           | Azelaic Acid |
| olive young                                                                           |                 3 | Breakout           | Azelaic Acid |
| cos de baha azelaic acid 10 serum                                                     |                 3 | Breakout           | Azelaic Acid |
| azclear azelaic acid                                                                  |                 2 | Breakout           | Azelaic Acid |
| azelaic acid 20 percent                                                               |                 1 | Breakout           | Azelaic Acid |
| vt azelaic acid                                                                       |                 1 | Breakout           | Azelaic Acid |
| skin 1004 azelaic acid                                                                |                 1 | Breakout           | Azelaic Acid |
| body lotion olumu                                                                     |                11 | Breakout           | Body Lotion  |
| body lotion olumo                                                                     |                 1 | Breakout           | Body Lotion  |
| pherini body lotion                                                                   |                 1 | Breakout           | Body Lotion  |
| moton hair and body mist                                                              |                 1 | Breakout           | Body Mist    |
| beverly secret body mist                                                              |                 1 | Breakout           | Body Mist    |
| kojic face and body scrub                                                             |                 5 | Breakout           | Body Scrub   |
| skinflair glutathione body scrub                                                      |                 3 | Breakout           | Body Scrub   |
| kojic face and body scrub 150g                                                        |                 3 | Breakout           | Body Scrub   |
| plu body scrub                                                                        |                 2 | Breakout           | Body Scrub   |
| alpha glowhite body lotion                                                            |                 2 | Breakout           | Body Serum   |


### Key Findings — Analysis 4
- **Total keywords tracked:** 71
- **Rising trends (p<0.05):** 45
- **Declining trends (p<0.05):** 10
- **Stable trends:** 16
- **Underserved niches (high demand, low supply):** 6


---

## Analysis 5 — Brand Health & Customer Satisfaction


### M5.1 — Brand Health Scorecard (Top 30 by review volume)
*Weighted rating weights each product's rating by its review count for accuracy.*

| brand_clean     |   weighted_avg_rating |   simple_avg_rating |   total_reviews |   total_products |   median_price |   avg_price |
|:----------------|----------------------:|--------------------:|----------------:|-----------------:|---------------:|------------:|
| Cosrx           |                  4.61 |                4.61 |          143845 |               70 |          12750 |     13245.4 |
| Emina           |                  4.46 |                4.75 |           98526 |              141 |          16450 |     29107.8 |
| Skintific       |                  4.74 |                4.86 |           84513 |              135 |          14450 |     51418.7 |
| Wardah          |                  4.37 |                5.27 |           77640 |              178 |          14450 |     33893.6 |
| Maybelline      |                  4.59 |                6.36 |           62946 |               60 |          14450 |     59264.1 |
| Avoskin         |                  4.6  |                4.78 |           51770 |               89 |          14960 |     72164.2 |
| Nivea           |                  4.63 |                4.8  |           46107 |               94 |          17400 |     30065.2 |
| Make Over       |                  4.53 |                4.76 |           45470 |              118 |          14450 |     67075.9 |
| Derma Angel     |                  4.72 |                4.82 |           40994 |               47 |          14450 |     14031.1 |
| Npure           |                  4.76 |                4.8  |           40949 |               70 |          14450 |     32853.8 |
| Esqa            |                  4.67 |                4.8  |           36909 |               71 |          14450 |     64452.8 |
| Skin1004        |                  4.74 |                4.73 |           36740 |               60 |          12750 |     14306.3 |
| Azarine         |                  4.71 |                6.06 |           32853 |               55 |          12750 |     18802.7 |
| Senka           |                  4.61 |                4.8  |           26964 |               23 |          12750 |     25923.5 |
| Rose All Day    |                  4.69 |                4.85 |           26546 |               92 |          50200 |     49297   |
| Vaseline        |                  4.66 |                4.71 |           23978 |               18 |          14450 |     13694.4 |
| Loreal Paris    |                  4.65 |                4.71 |           23798 |               71 |          12750 |     39829.3 |
| Blp Beauty      |                  4.56 |                4.77 |           22547 |               69 |          14450 |     58644.4 |
| Mediheal        |                  4.73 |                4.82 |           21685 |               50 |          12750 |     14147.4 |
| Dear Me Beauty  |                  4.68 |                4.81 |           21569 |               39 |          14450 |     46505.1 |
| Carasun         |                  4.71 |                4.78 |           20439 |               23 |          12750 |     13045.6 |
| Glad2Glow       |                  4.8  |                5.57 |           19580 |              132 |          12750 |     20324.8 |
| Cetaphil        |                  4.43 |                4.83 |           19431 |               41 |          64400 |    112078   |
| Pure Paw Paw    |                  4.75 |               10.49 |           19130 |               17 |          12750 |     15285.2 |
| Mother Of Pearl |                  4.74 |                4.87 |           18887 |               52 |          14450 |     55961.9 |
| Biore           |                  4.55 |                4.77 |           18459 |               22 |          27800 |     44647.7 |
| Barenbliss      |                  4.67 |                4.78 |           17994 |               51 |          12750 |     43236.2 |
| Hada Labo       |                  4.5  |                4.77 |           17422 |               48 |          45000 |     45478.9 |
| Pyunkang Yul    |                  4.65 |                4.62 |           17337 |               30 |          12750 |     46474   |
| Sukin           |                  4.56 |                4.56 |           16327 |               27 |          14450 |     18629.1 |


### M5.2 — Review Velocity (Reviews per Product, Top 20)
*Higher values suggest greater sales velocity and consumer engagement.*

| brand_clean   |   total_products |   total_reviews |   reviews_per_product |   weighted_avg_rating |
|:--------------|-----------------:|----------------:|----------------------:|----------------------:|
| Cosrx         |               70 |          143845 |                2054.9 |                  4.61 |
| Silcot        |                6 |            9227 |                1537.8 |                  4.66 |
| Vaseline      |               18 |           23978 |                1332.1 |                  4.66 |
| Senka         |               23 |           26964 |                1172.3 |                  4.61 |
| Pure Paw Paw  |               17 |           19130 |                1125.3 |                  4.75 |
| Maybelline    |               60 |           62946 |                1049.1 |                  4.59 |
| Sugarpot      |                4 |            4124 |                1031   |                  4.58 |
| Skin Aqua     |                9 |            8524 |                 947.1 |                  4.56 |
| Benton        |                8 |            7325 |                 915.6 |                  4.44 |
| Carasun       |               23 |           20439 |                 888.7 |                  4.71 |
| Derma Angel   |               47 |           40994 |                 872.2 |                  4.72 |
| Biore         |               22 |           18459 |                 839   |                  4.55 |
| Bio Oil       |               10 |            7750 |                 775   |                  4.44 |
| Emina         |              141 |           98526 |                 698.8 |                  4.46 |
| Bioderma      |               22 |           14021 |                 637.3 |                  4.57 |
| Skintific     |              135 |           84513 |                 626   |                  4.74 |
| Skin1004      |               60 |           36740 |                 612.3 |                  4.74 |
| Sukin         |               27 |           16327 |                 604.7 |                  4.56 |
| Azarine       |               55 |           32853 |                 597.3 |                  4.71 |
| Npure         |               70 |           40949 |                 585   |                  4.76 |


### M5.3 — Price-to-Rating Elasticity
- **Regression:** log(price) = 9.8124 + 0.0240 × rating
- **Interpretation:** Each 1.0-point increase in rating is associated with a **2.4% change** in price
- **R² = 0.0050** | **p-value = 0.000000**
- **n = 7,218** products in regression
- ✅ **Statistically significant** — rating has a measurable association with price

### Key Findings — Analysis 5
- **Products with ratings:** 7,242
- **Brands with ratings:** 407
- **Overall weighted average rating:** 4.63


---

## Analysis 6 — Ad Campaign Lifecycle & Fatigue


### M6.1 — Ad Lifespan by Advertiser (Top 20)
*Median campaign duration in days. Long lifespans may indicate evergreen content or ad fatigue risk.*

| store_name     |   ad_count |   mean_days |   median_days |   p25_days |   p75_days |   max_days |
|:---------------|-----------:|------------:|--------------:|-----------:|-----------:|-----------:|
| beautyhaul     |          1 |           1 |             1 |          1 |          1 |          1 |
| general_market |        290 |           1 |             1 |          1 |          1 |          1 |
| guardian       |        594 |           1 |             1 |          1 |          1 |          1 |
| sociolla       |         10 |           1 |             1 |          1 |          1 |          1 |
| watson         |        395 |           1 |             1 |          1 |          1 |          1 |


**Overall Ad Lifespan Distribution:**
- Mean: 1.0 days | Median: 1.0 days
- IQR: 1 – 1 days
- Max: 1 days

### M6.2 — Ads per Advertiser (Creative Volume)
*Total ad creatives per advertiser and active/total ratio.*

| store_name     |   total_ads |   active_ads |   active_ratio |
|:---------------|------------:|-------------:|---------------:|
| general_market |        1831 |         1825 |           99.7 |
| guardian       |        1631 |         1625 |           99.6 |
| watson         |         615 |          612 |           99.5 |
| sociolla       |          74 |           69 |           93.2 |
| beautyhaul     |          24 |           19 |           79.2 |
| dandanku       |           2 |            1 |           50   |


### M6.3 — Media Format Distribution (Top 20 Advertisers)
| store_name     |   carousel |   unknown |   video |   total |
|:---------------|-----------:|----------:|--------:|--------:|
| general_market |        278 |      1086 |     467 |    1831 |
| guardian       |         61 |       943 |     627 |    1631 |
| watson         |         72 |       315 |     228 |     615 |
| sociolla       |         40 |        27 |       7 |      74 |
| beautyhaul     |          9 |         2 |      13 |      24 |
| dandanku       |          2 |         0 |       0 |       2 |


### Key Findings — Analysis 6
- **Total ads with duration data:** 1,290
- **Total unique advertisers:** 6


---

## Analysis 7 — Macro-Economic Impact on Beauty Spend


### M7.1 — E-commerce Transaction Value Growth (2014–2025)
*Source: Bank Indonesia historical data.*

|   Year |   Transaction_Value_Trillion_IDR |   YoY_Growth_Pct | Description                                                            |
|-------:|---------------------------------:|-----------------:|:-----------------------------------------------------------------------|
|   2014 |                             34.9 |            nan   | Formative period of modern e-commerce in Indonesia                     |
|   2015 |                             46.2 |             32.4 | Early growth of e-commerce platforms                                   |
|   2016 |                             62.4 |             35.1 | First generation of e-commerce campaigns (Harbolnas)                   |
|   2017 |                             85   |             36.2 | Expansion of logistics and digital payment infrastructure              |
|   2018 |                            106   |             24.7 | Penetration surge of e-commerce unicorns (Tokopedia/Shopee/Lazada)     |
|   2019 |                            205.5 |             93.9 | Pre-pandemic e-commerce development                                    |
|   2020 |                            266.3 |             29.6 | Surge in online shopping due to PSBB (Large-Scale Social Restrictions) |
|   2021 |                            401   |             50.6 | Peak of public online shopping acceleration                            |
|   2022 |                            476.3 |             18.8 | Trend of secondary product purchases (including beauty)                |
|   2023 |                            453.7 |             -4.7 | Market correction (full normalization of offline activities)           |
|   2024 |                            487   |              7.3 | Returning to positive growth towards industry maturity (projection)    |
|   2025 |                            525.5 |              7.9 | Steady expansion and integration of social commerce (projection)       |


**E-commerce CAGR (2014–2025):** 28.0%

### M7.2 — Indonesia E-commerce Market Structure (2024)
*Source: BPS (Badan Pusat Statistik).*

| Indicator                                   |   Year |   Value | Unit         | Notes                                 |
|:--------------------------------------------|-------:|--------:|:-------------|:--------------------------------------|
| Total E-Commerce Businesses                 |   2024 |    4.4  | Million      | 15.3% YoY growth                      |
| Businesses Selling Online                   |   2024 |   42.02 | Percentage   | Proportion of all businesses          |
| Total Transaction Value                     |   2024 | 1288.93 | Trillion IDR | Increased by 17.08% from 2023         |
| Micro-Scale E-Commerce Businesses           |   2024 |   97.38 | Percentage   | Proportion of e-commerce businesses   |
| Top Sector: Wholesale and Retail Trade      |   2024 |   31.88 | Percentage   | Proportion of e-commerce businesses   |
| Top Sector: Accommodation and Food/Beverage |   2024 |   23.97 | Percentage   | Proportion of e-commerce businesses   |
| Top Sector: Industry                        |   2024 |   20.66 | Percentage   | Proportion of e-commerce businesses   |
| Transaction Value from Non-Marketplace      |   2024 |   84.21 | Percentage   | E.g., social media, instant messaging |


### M7.3 — E-commerce Growth Trajectory Analysis
- **Peak growth year:** 2019 (93.9%)
- **Lowest growth year:** 2023 (-4.7%)
- **Average annual growth:** 30.2%
- **2023 contraction:** The market corrected by 4.7% as offline retail resumed post-pandemic

### M7.4 — Provincial Market Readiness Index
*Combines GDP per capita, internet penetration, and population for geographic targeting.*

| Province                |   GDP_per_Capita_Thousand_Rp |   Urban |   Rural |   Urban_Rural |   Population (Thousands) |   Annual Population Growth Rate |   Internet_Users_Thousands |
|:------------------------|-----------------------------:|--------:|--------:|--------------:|-------------------------:|--------------------------------:|---------------------------:|
| Jakarta                 |                       344383 |   87.84 |  nan    |         87.84 |                  10678   |                            0.23 |                   9379.56  |
| East Kalimantan         |                       212117 |   87.33 |   77.91 |         84.44 |                   4267.6 |                            2.67 |                   3603.56  |
| North Kalimantan        |                       198677 |   81.92 |   69.24 |         77.44 |                    749.4 |                            1.39 |                    580.335 |
| Riau                    |                       165350 |   84.3  |   73.2  |         77.68 |                   6811.2 |                            1.34 |                   5290.94  |
| Riau Islands            |                       161424 |   91.52 |   69.66 |         89.26 |                   2213.5 |                            1.48 |                   1975.77  |
| West Papua              |                       131636 |   79.14 |   55.75 |         62.96 |                    587.6 |                            1.68 |                    369.953 |
| Central Sulawesi        |                       120750 |   75.99 |   55.7  |         62.44 |                   3156.1 |                            1.18 |                   1970.67  |
| Central Papua           |                       118774 |   82.62 |   12.3  |         28.71 |                   1492.3 |                            1.49 |                    428.439 |
| Jambi                   |                        86775 |   78.17 |   68.55 |         71.76 |                   3768.5 |                            1.28 |                   2704.28  |
| Papua                   |                        81009 |   77.56 |   39.32 |         62.24 |                   1073.6 |                            1.34 |                    668.209 |
| Central Kalimantan      |                        79320 |   84.29 |   68.19 |         75.23 |                   2845   |                            1.35 |                   2140.29  |
| East Java               |                        75770 |   75.22 |   61.69 |         69.36 |                  42089.3 |                            0.73 |                  29193.1   |
| South Sumatra           |                        75132 |   80.34 |   64.5  |         70.54 |                   8928.5 |                            1.12 |                   6298.16  |
| North Sumatra           |                        73575 |   77.43 |   69.69 |         74.15 |                  15785.8 |                            1.37 |                  11705.2   |
| South Sulawesi          |                        73573 |   78.63 |   62.43 |         70.1  |                   9563.1 |                            1.11 |                   6703.73  |
| North Maluku            |                        71517 |   80.1  |   50.46 |         59.17 |                   1373.8 |                            1.45 |                    812.877 |
| Banten                  |                        70276 |   79.82 |   56.77 |         75.17 |                  12537.4 |                            1.1  |                   9424.36  |
| Bangka Belitung Islands |                        70193 |   80.08 |   70.41 |         76.06 |                   1550.8 |                            1.34 |                   1179.54  |
| North Sulawesi          |                        69352 |   75.08 |   60.13 |         68.44 |                   2721.4 |                            0.79 |                   1862.53  |
| Southeast Sulawesi      |                        67840 |   78.79 |   64.96 |         70.36 |                   2836.7 |                            1.65 |                   1995.9   |
| Bali                    |                        67318 |   81.73 |   66.39 |         77.56 |                   4461.3 |                            0.69 |                   3460.18  |
| South Kalimantan        |                        67122 |   80.63 |   68.96 |         74.82 |                   4323.3 |                            1.26 |                   3234.69  |
| South Papua             |                        61622 |   74.09 |   33.58 |         48.44 |                    549.7 |                            1.44 |                    266.275 |
| Southwest Papua         |                        59064 |   77.98 |   53.4  |         65.75 |                    636.4 |                            1.57 |                    418.433 |
| West Sumatra            |                        57083 |   79.16 |   69.78 |         74.59 |                   5914.3 |                            1.41 |                   4411.48  |
| West Java               |                        56082 |   79.42 |   65.35 |         76.62 |                  50759   |                            1.06 |                  38891.5   |
| West Kalimantan         |                        52703 |   83.78 |   64.02 |         71.57 |                   5766   |                            1.33 |                   4126.73  |
| Yogyakarta              |                        51486 |   83.98 |   68.24 |         80.1  |                   3781.5 |                            0.64 |                   3028.98  |
| Lampung                 |                        51387 |   77.24 |   71.37 |         73.37 |                   9522.9 |                            1.18 |                   6986.95  |
| Bengkulu                |                        49233 |   81.96 |   65.01 |         70.72 |                   2138   |                            1.3  |                   1511.99  |


**GDP ↔ Internet Penetration Correlation:**
- Spearman's ρ = 0.383 (p = 0.0175)
- ⚠️ Weak correlation — GDP and internet penetration are somewhat independent

### Key Findings — Analysis 7
- **E-commerce market CAGR:** 28.0%
- **2024 total e-commerce value:** IDR 487 Trillion
- **Provinces analyzed:** 38


---

## Analysis 8 — Digital Payment Infrastructure & Market Readiness


### M8.1 — Digital Payment Compound Annual Growth Rates (CAGR)
| Payment Channel   |   CAGR (%) | Period    |
|:------------------|-----------:|:----------|
| QRIS              |      206   | 2019–2025 |
| Electronic Money  |      121.6 | 2012–2025 |
| Digital Banking   |       23.9 | 2017–2025 |


### QRIS Growth Trajectory
*Year-over-year growth in QRIS transaction value and volume.*

|   Year |   Transaction_Volume_Million |   Transaction_Value_Trillion_IDR |   Number_of_Users_Million |   Number_of_Merchants_Million | Description                                                                           |   Value_YoY_Growth |   Volume_YoY_Growth |
|-------:|-----------------------------:|---------------------------------:|--------------------------:|------------------------------:|:--------------------------------------------------------------------------------------|-------------------:|--------------------:|
|   2019 |                         14.6 |                              1.4 |                       1.5 |                           1.7 | Initial implementation of national QRIS                                               |              nan   |               nan   |
|   2020 |                        131.7 |                             11.3 |                       5.8 |                           5.8 | Pandemic period forced QRIS adoption                                                  |              707.1 |               802.1 |
|   2021 |                        373.1 |                             27.7 |                      14.8 |                          14.7 | Massive growth of MSME merchants                                                      |              145.1 |               183.3 |
|   2022 |                       1000   |                             98.5 |                      28.7 |                          22   | Expansion of Cross-Border QRIS and retail adoption                                    |              255.6 |               168   |
|   2023 |                       2140   |                            230   |                      45.8 |                          30.4 | Exponential growth in value and volume                                                |              133.5 |               114   |
|   2024 |                       6240   |                            659.9 |                      50.5 |                          32.7 | Mid-year data / year-end projection                                                   |              187   |               191.6 |
|   2025 |                       9500   |                           1150   |                      62   |                          38.5 | Continued expansion into rural areas and deeper cross-border integration (projection) |               74.3 |                52.2 |


### Electronic Money Growth Trajectory
|   Year |   Transaction_Volume_Billion |   Transaction_Value_Trillion_IDR |   Value_YoY_Growth | Description                                                           |
|-------:|-----------------------------:|---------------------------------:|-------------------:|:----------------------------------------------------------------------|
|   2012 |                          0   |                              0.1 |              nan   | Introduction of card-based electronic money                           |
|   2013 |                          0   |                              0.2 |               50   | Initial adoption by toll roads and public transit                     |
|   2014 |                          0   |                              0.3 |               86.7 | Very early period of electronic money                                 |
|   2015 |                          0.5 |                              5.3 |             1785.7 | Early adoption of e-wallets                                           |
|   2016 |                          0.7 |                              7.1 |               33.7 | Beginning of e-wallet popularity (GoPay etc.)                         |
|   2017 |                          0.9 |                             12.4 |               75.2 | Massive promotion of digital wallets                                  |
|   2018 |                          2.9 |                             47.2 |              281.5 | Surge in penetration of ride-hailing & food delivery apps             |
|   2019 |                          7   |                            473.4 |              903.3 | Electronic money adoption begins massively on a national scale        |
|   2020 |                         15   |                            505   |                6.7 | Volume rose rapidly due to PSBB (micro transactions)                  |
|   2021 |                          8.3 |                            786.4 |               55.7 | Transaction value increased rapidly post-pandemic                     |
|   2022 |                         12.3 |                           1180   |               50   | Economic recovery and online shopping                                 |
|   2023 |                         20.4 |                           1860   |               57.6 | Digitalization acceleration and e-commerce integration                |
|   2024 |                         21.7 |                           2500   |               34.4 | Year-end projection with strong growth                                |
|   2025 |                         24.5 |                           3100   |               24   | Continued robust expansion into tier-2 and tier-3 cities (projection) |


### M8.2 — Payment-to-Commerce Conversion Ratio
*What fraction of total digital payment activity flows through e-commerce (%).*

|   Year |   Ecom_Value_T_IDR |   Total_Digital_Payment_T_IDR |   Payment_to_Commerce_Ratio |
|-------:|-------------------:|------------------------------:|----------------------------:|
|   2019 |              205.5 |                       20726.8 |                        0.99 |
|   2020 |              266.3 |                       27552.3 |                        0.97 |
|   2021 |              401   |                       40655.2 |                        0.99 |
|   2022 |              476.3 |                       53823.5 |                        0.88 |
|   2023 |              453.7 |                       60568   |                        0.75 |
|   2024 |              487   |                       66571.9 |                        0.73 |
|   2025 |              525.5 |                       73750   |                        0.71 |


### M8.3 — QRIS User Penetration Analysis (2025)
- **Total Indonesian population:** 568.9 million
- **Average internet penetration:** 68.2%
- **Estimated internet users:** 387.8 million
- **QRIS registered users:** 62.0 million
- **QRIS penetration among internet users:** 16.0%
- **Headroom remaining:** 84.0%
- 🟢 **Significant growth runway** — Over 84% of internet users have not yet adopted QRIS

### Combined Digital Payment Landscape (Latest Year)
| Channel          |   Value (T IDR) | Users/Volume   |
|:-----------------|----------------:|:---------------|
| QRIS             |            1150 | 62.0M users    |
| Electronic Money |            3100 | 24.5B txns     |
| Digital Banking  |           69500 | 23.5B txns     |
| ATM/Debit        |            8050 | Traditional    |
| Credit Card      |             475 | Traditional    |


### Key Findings — Analysis 8
- **QRIS CAGR:** 206.0% (2019–2025)
- **E-money CAGR:** 121.6% (2012–2025)
- **Digital Banking CAGR:** 23.9% (2017–2025)
- **QRIS user penetration:** 16.0% of internet users
