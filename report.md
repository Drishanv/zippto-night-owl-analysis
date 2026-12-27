# Zippto Night Owl — Data Analysis & Decision Report

**Decision:** Do not scale blanket free midnight-to-4 AM delivery yet. Continue only with a targeted, time-boxed optimisation pilot. Demand and repeat usage are real, but fully-loaded night contribution remains negative and free delivery worsens order-level economics.

## Executive summary
- Cleaned delivered orders: **316,981**. Launch cohort: **173,726** delivered orders; **16.89%** are night orders.
- Fully-loaded contribution margin: **Night ₹-21.52/order** vs **Day ₹97.17/order**.
- Night on-time rate is **80.31%** vs **66.58%** by day; night AOV is lower (**₹475.08** vs **₹575.30**).
- Night repeat rate is **85.72%** among night customers. This supports habit formation, but it does not offset negative unit economics.
- Free delivery increased night orders per assigned user by **14.85%** (0.7467 vs 0.6501; 95% CI for absolute difference **0.0670 to 0.1262**; p<0.001). Night conversion changed by only **+0.35 percentage points** and was not statistically significant (p=0.384).
- Average contribution per night order was **₹-32.93** in free delivery vs **₹-8.29** in control. AOV was similar (₹475.54 vs ₹474.54), while average delivery fee fell from ₹25 to ₹0.

## CFO memo (one page)

**To:** CFO and Growth leadership  
**Subject:** Midnight–4 AM delivery — economics and experiment decision  
**Recommendation:** Do not expand blanket free delivery. Maintain a controlled night service footprint while testing a narrower offer and operational cost levers. Reassess after another four weeks using customer-level randomisation and fully loaded margin.

**Evidence 1 — Night service is currently loss-making.** Fully-loaded contribution is **₹-21.52 per night order**, compared with **₹97.17 per day order**. The night margin includes hourly rider costs, ₹7 packaging and ₹2,300 per enabled store per night. Hyderabad is weakest at **₹-52.14/night order**, followed by Gurugram at **₹-50.65**.

**Evidence 2 — The free-delivery offer increases frequency, not conversion materially.** Free delivery produces **0.7467 night orders per assigned user** vs **0.6501** in control, a **14.85% lift** (95% CI 0.0670–0.1262; p<0.001). But conversion is 21.53% vs 21.18%, a non-significant difference (p=0.384). This suggests additional repeat frequency among adopters rather than a broad acquisition/conversion effect.

**Evidence 3 — The subsidy directly worsens unit economics and its lift fades.** Free-delivery night orders have **₹-32.93 contribution/order** vs **₹-8.29** for control; AOV is nearly unchanged. Weekly frequency lift declines from roughly **36.6% in launch week** to approximately **0% in the final observed week**, consistent with a novelty effect or diminishing incremental response.

**Risks and caveats:** The post-launch window is only eight weeks; novelty is suggestive, not a long-run causal model. AOV and margin comparisons are descriptive order-level summaries, not customer-clustered causal estimates. Randomisation appears balanced by group size and city mix (city chi-square p=0.492), but the extract does not provide a full pre-period behaviour diagnostic. Store fixed costs are allocated across city night orders; a different store-level allocation convention could shift city rankings. Refunds are linked to original delivered orders by the `-R` suffix.

**Actions:** (1) Stop blanket free delivery; test targeted eligibility/caps. (2) Prioritise Hyderabad and Gurugram for rider/store cost redesign and service-area/time-window pruning. (3) Test higher basket thresholds, paid delivery, batching and demand shaping. (4) Run a pre-registered follow-up with user-level outcomes, cluster-robust inference and at least four more weeks of observation.

## Data quality and cleaning
- Raw rows: **340,249**; duplicate order rows removed: **3,702** (deduplicated by `order_id`, preferring app copy where a legacy/app mirror exists).
- UTC-stamped raw rows: **102,224**. ISO timestamps ending in `Z` were converted from UTC to IST (+05:30). Naive app timestamps (**238,025**) were retained as IST and not shifted.
- Test rows removed after deduplication: **900**. Cancelled rows excluded: **8,691**. Refund rows retained separately: **10,005** after deduplication.
- 13 raw city labels normalised to Bengaluru, Mumbai, Gurugram and Hyderabad.
- Delivered metric base: **316,981** delivered, non-test, deduplicated rows. Launch cohort: **173,726** delivered orders.
- Refund rows have negative GMV and `-R` IDs; linked to base order IDs for net GMV/refund rate, but not counted as delivered orders.

## Unit economics
Net revenue = **22% × (GMV − discount) + delivery fee**. Contribution = net revenue − rider cost by hour − ₹7 packaging − night store cost. The ₹2,300 store cost is charged for every enabled store-night from launch through the last delivered launch-cohort date; fixed cost is allocated across each city's night orders, so zero-order store-nights would still remain in the fixed-cost denominator.

| city_clean   | hour_band           |   orders |      net_revenue |       rider_cost |   packaging_cost |   store_cost |      contribution |   cm_per_order |
|:-------------|:--------------------|---------:|-----------------:|-----------------:|-----------------:|-------------:|------------------:|---------------:|
| Bengaluru    | Day (04:00–23:59)   |    48679 |      6.75659e+06 |      1.69474e+06 |           340753 |            0 |       4.7211e+06  |       96.9842  |
| Bengaluru    | Night (00:00–03:59) |    10070 |      1.15193e+06 | 584060           |            70490 |       515200 |  -17815.7         |       -1.76919 |
| Gurugram     | Day (04:00–23:59)   |    25770 |      3.59326e+06 | 897068           |           180390 |            0 |       2.5158e+06  |       97.6252  |
| Gurugram     | Night (00:00–03:59) |     5239 | 590355           | 303862           |            36673 |       515200 | -265380           |      -50.6547  |
| Hyderabad    | Day (04:00–23:59)   |    25581 |      3.55412e+06 | 890202           |           179067 |            0 |       2.48485e+06 |       97.1365  |
| Hyderabad    | Night (00:00–03:59) |     5061 | 580269           | 293538           |            35427 |       515200 | -263896           |      -52.1431  |
| Mumbai       | Day (04:00–23:59)   |    44353 |      6.1633e+06  |      1.54426e+06 |           310471 |            0 |       4.30857e+06 |       97.1426  |
| Mumbai       | Night (00:00–03:59) |     8973 |      1.01402e+06 | 520434           |            62811 |       515200 |  -84421.6         |       -9.4084  |

## Experiment readout
All assigned users are retained in the denominator, including users with zero night orders. Frequency is the primary outcome; Welch's two-sample test and a 95% CI are reported for the user-level count. Conversion is any night order and is tested with a two-proportion test. Group sizes are **21,098 free delivery** and **20,902 control**. City composition is closely matched (chi-square p=0.492; each city differs by only a few tenths of a percentage point between arms). The AOV difference among night purchasers is not significant (₹473.89 vs ₹474.34; 95% CI for difference -₹6.45 to ₹5.56; p=0.884). Contribution margin per assigned user is worse in free delivery (-₹24.59 vs -₹5.39; 95% CI for difference -₹20.51 to -₹17.89; p<0.001).

| group         |   assigned_users |   night_converters |   conversion_rate |   night_orders_per_assigned_user |   night_orders |   order_aov |   cm_per_night_order |   avg_delivery_fee |
|:--------------|-----------------:|-------------------:|------------------:|---------------------------------:|---------------:|------------:|---------------------:|-------------------:|
| control       |            20902 |               4426 |          0.21175  |                         0.650129 |          13589 |     474.543 |             -8.29407 |                 25 |
| free_delivery |            21098 |               4542 |          0.215281 |                         0.746706 |          15754 |     475.536 |            -32.9317  |                  0 |

| metric                                      |   free_delivery |    control |   absolute_difference |   relative_lift_pct |     ci95_low |   ci95_high |      p_value |
|:--------------------------------------------|----------------:|-----------:|----------------------:|--------------------:|-------------:|------------:|-------------:|
| Night orders per assigned user              |        0.746706 |   0.650129 |             0.0965767 |            14.855   |   0.0669603  |   0.126193  | 1.66098e-10  |
| Night conversion rate                       |        0.215281 |   0.21175  |             0.003531  |             1.66753 |  -0.00430719 |   0.0113692 | 0.383747     |
| Customer mean AOV among night purchasers    |      473.893    | 474.338    |            -0.445021  |           nan       |  -6.44727    |   5.55723   | 0.884462     |
| Contribution margin per assigned user (ITT) |      -24.5903   |  -5.39221  |           -19.198     |           nan       | -20.5053     | -17.8908    | 3.28941e-180 |

Weekly treatment lift declines over the observed eight weeks: from ~36.6% in week one to ~0% in the final week. This is consistent with novelty decay, but should be treated as a descriptive trajectory, not proof of the mechanism.

## Bonus analyses
Night customers placed an average of **3.44 day orders per customer**, versus **3.97** among customers with no night orders (median 3 for both; Welch p<0.001). This does not support the claim that night users also buy more during the day in this observation window. A simple OLS trend on eight weekly night-order totals projects approximately **3,436, 3,384, 3,332 and 3,281** night orders over the next four weeks. This is a directional baseline only; it has no holiday, weekday seasonality or intervention adjustment.

## AI judgment
AI was used to accelerate code scaffolding, query drafting and report structure. The numbers were independently recomputed from source CSVs and written to machine-readable outputs. An initial timestamp conversion incorrectly shifted naive IST values; paired app/legacy copies exposed the issue. The final pipeline treats UTC-stamped and naive IST timestamps separately. This is an example of why generated code must be tested against source-system semantics.

## Limitations
The assignment data provides eight post-launch weeks. The experiment readout is an intent-to-treat comparison of assigned users, but the provided fields do not expose every possible pre-treatment balance variable. AOV and CM are descriptive order-level metrics; formal causal inference should aggregate to user-level or use cluster-robust errors. The final observed launch date is determined by delivered records in the source extract.
