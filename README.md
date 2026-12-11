# Malaysian Grocery Price Intelligence

> Which grocery chains are really cheapest, which prices are about to spike, and where can a family save the most?
> An end-to-end analytics project on **live government price data**, refreshed every month.

**Tools:** SQL (DuckDB) · SAS · SPSS · Python (pandas, LightGBM, scikit-learn, SHAP) · Power BI · GitHub Actions

![CI](https://github.com/imben03/grocery_price_intelligence/actions/workflows/ci.yml/badge.svg)

<!-- Replace with your dashboard screenshot -->
![Dashboard](dashboard/screenshots/overview.png)

---

## Key findings
<!-- Fill these in from notebooks/07_results_summary.ipynb -->
- **Cheapest chain:** _____ is on average __% below the national median price.
- **Store types:** hypermarkets vs mini-markets differ significantly (ANOVA, p < ___).
- **Store clusters:** 4 pricing types found: _____, _____, _____, _____.
- **Forecasting:** 4-week-ahead MAPE of __% vs __% for the naive baseline.
- **Price spikes:** __ unusual price jumps flagged in the last quarter, e.g. _____.

## Business problem
Malaysian households face rising living costs, and prices for the same item vary widely between stores.
This project answers three questions for **shoppers and retailers**:
1. How do prices compare across chains, store types and states?
2. Can we forecast prices for everyday items 4 weeks ahead?
3. Can we automatically detect unusual price spikes?

## Data
| Source | What | Update |
|---|---|---|
| [PriceCatcher (DOSM / KPDN)](https://open.dosm.gov.my/data-catalogue/pricecatcher) | Daily store-level prices of everyday items | Daily |
| [data.gov.my – fuel prices](https://data.gov.my/data-catalogue/fuelprice) | Weekly RON95 / diesel prices | Weekly |
| [data.gov.my – exchange rates](https://data.gov.my/data-catalogue/exchangerates) | Ringgit exchange rates (BNM) | Daily |

All data is open under CC BY 4.0. Note: DOSM recommends using PriceCatcher **alongside** official CPI data, not as a replacement, so this project is about price *comparison*, not measuring inflation.

## Architecture
```
data.gov.my  ──Python──►  data/raw (Parquet)
                              │  SQL (DuckDB)
                              ▼
            staging ──► warehouse (star schema) ──► marts
                                                    │
              ┌──────────────┬──────────────────────┼──────────────┐
              ▼              ▼                      ▼              ▼
        SAS: clean &   SPSS: ANOVA &        Python: forecast   Power BI
        standardise    store clusters       & spike detection  dashboard
```

## Repository structure
```
config/      settings (items, dates, paths)
sql/         schema, warehouse, marts, analysis queries
sas/         import, cleaning, weekly panel
spss/        ANOVA and cluster analysis syntax + output
src/         reusable Python: ingest, warehouse build, features, models
tests/       unit tests for the parts that are easy to get subtly wrong
notebooks/   01-07, in order: overview → results
dashboard/   Power BI file and screenshots
reports/     executive summary and figures
```

## How to run
```bash
python -m venv .venv
.venv\Scripts\activate            # Windows  (Mac/Linux: source .venv/bin/activate)
pip install -r requirements.txt

python run_pipeline.py            # download data, build warehouse, export files
python -m src.features.build_features
python -m src.models.train_forecast
python -m src.models.detect_anomalies
```
Checks (also run on every push by GitHub Actions):
```bash
pip install -r requirements-dev.txt
ruff check . && pytest
```

Then run the SAS programs (`sas/01-03`) in SAS OnDemand and the SPSS syntax (`spss/01-02`).
Notebooks `01`–`07` walk through the analysis.

## Methods
- **SQL:** star schema, window functions, price index vs national median
- **SAS:** de-duplication, unit standardisation (price per kg / litre / piece), percentile-based outlier flags
- **SPSS:** one-way and two-way ANOVA with post-hoc tests, Ward + k-means clustering
- **ML:** LightGBM with lag features and fuel prices, time-based validation, SHAP explanations; Isolation Forest + robust z-score for spikes

## Limitations
- PriceCatcher covers selected stores and items, not every shop in Malaysia.
- Item units vary; unit standardisation rules may not cover every item.
- Forecasts assume no sudden policy changes (e.g. subsidy removal).

## Author
**Benedict Kamazima** · MSc Data Science & Business Analytics · [LinkedIn](https://www.linkedin.com/in/benedict-kamazima)
