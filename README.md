# Zippto Night Owl — Night Delivery Experiment

**Decision:** Do not scale blanket free night delivery yet. Night demand and repeat behaviour are strong, but fully-loaded night contribution margin remains negative. Pilot targeted changes and retest economics before expansion.

## Project contents
- `analysis.py` — reproducible cleaning, metric construction, experiment readout and output generation.
- `dashboard.py` — interactive Streamlit dashboard with city, hour band, week and experiment filters plus order drill-down.
- `sql/analysis_queries.sql` — SQL equivalents for the 12 business questions.
- `outputs/answer_table.csv` — 12 answers with query logic.
- `outputs/data_quality.csv` — issue counts and treatment.
- `outputs/city_mapping.csv` — observed city labels and canonical mapping.
- `outputs/cleaned_delivered_orders.csv` — all-period cleaned delivered base for Q1.
- `outputs/unit_economics.csv` — city × hour-band margin build-up.
- `outputs/experiment_readout.csv`, `experiment_inference.csv`, `weekly_experiment.csv` — experiment outcomes, inference and weekly trend.
- `outputs/cleaned_launch_orders.csv` — dashboard-ready cleaned launch cohort.
- `report.pdf` and `report.md` — full decision report.
- `CFO_memo.pdf` — standalone one-page decision memo.
- `data/` — source data supplied with the assignment.

## Reproduce
```bash
pip install -r requirements.txt
python analysis.py
streamlit run dashboard.py
```

## Cleaning decisions
1. Deduplicate by `order_id`; where app and legacy POS copies coexist, retain the app row. This avoids counting mirrored source-system copies twice.
2. `created_at` values ending in `Z` are UTC and are converted to IST (+05:30). Naive timestamps are treated as already-IST app timestamps and are not shifted.
3. Canonicalise city labels: Bombay→Mumbai; Bangalore/BLR→Bengaluru; Gurgaon→Gurugram; Hyd→Hyderabad (case variants included).
4. Exclude `is_test=True`, cancelled rows and non-delivered rows from delivered-order metrics.
5. Refund rows are negative GMV rows with `-R` order IDs. Link them to the base order ID and use them for net GMV/refund rates, not as delivered orders.
6. Revenue = 22% × (GMV − discount) + delivery fee. Contribution = net revenue − hourly rider cost − ₹7 packaging − night store cost.
7. Night store fixed cost is ₹2,300 per enabled store per calendar night from launch through the last delivered launch-cohort date. All enabled store-nights are included; city fixed costs are allocated across that city's delivered night orders.

## Experiment method
Randomisation is assessed by assigned-user counts and city mix. The primary frequency outcome is night orders per assigned user, with zero-order assigned users retained. Welch's two-sample t-test and a normal 95% CI are used for the user-level count difference. Conversion is any night order and is compared using a two-proportion test. AOV and margin are descriptive order-level outcomes; order-level observations are not treated as independent user-level randomised units.

## AI judgment
AI assisted with code scaffolding, metric definitions and report drafting. Every key number was recomputed from the supplied CSVs with Python and exported to auditable CSV outputs. One initial timestamp implementation incorrectly shifted naive IST timestamps; checking paired app/legacy records exposed the error, and the final pipeline parses UTC and naive IST timestamps separately. The final answer uses the corrected conversion.

## Limitations
- The assignment extract covers 8 weeks since launch, ending with the latest delivered launch-cohort date in the source data.
- The experiment is evaluated on assigned customers present in the assignment file; causal interpretation assumes assignment integrity and no material spillovers.
- Weekly frequency is a trajectory check, not a formal novelty-effect model; the short post-launch window limits long-run habit claims.
- AOV and margin comparisons are descriptive; customer-level clustering would be preferable for formal inference on order-level metrics.

## Publish the live dashboard
1. Create a **public** GitHub repository and upload the contents of this folder (keep `dashboard.py`, `analysis.py`, `requirements.txt`, `data/` and `outputs/`).
2. In Streamlit Community Cloud, choose **New app**, connect the public repo, select `dashboard.py` as the main file, then deploy.
3. Paste the deployed Streamlit URL into the submission form. The dashboard reads the precomputed launch-cohort CSV in `outputs/`.
4. The public PDF report is `report.pdf`; the answer table with SQL is `outputs/answer_table.csv`.
