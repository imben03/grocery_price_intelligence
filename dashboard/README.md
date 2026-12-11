# Power BI dashboard

Save your Power BI file here as `grocery_prices.pbix` and screenshots in `screenshots/`.

## Connect the data
1. Run `python run_pipeline.py` (and the model scripts) so `data/processed/` is filled.
2. Power BI Desktop → **Get Data → Parquet** → pick files from `data/processed/`:
   - `item_week_state.parquet`
   - `chain_week_index.parquet`
   - `premise_price_index.parquet`
   - `item_month_change.parquet`
   - `forecast_test.parquet`, `price_anomalies.parquet`
   - `store_clusters.csv` (from SPSS)
3. After each monthly refresh, click **Refresh** in Power BI.

## Suggested pages
| Page | Visuals |
|---|---|
| 1. Overview | KPI cards (items tracked, stores, latest week), national price trend, top 5 movers this month |
| 2. Chain comparison | Bar chart of price index by chain (100 = national median), slicer by state |
| 3. Store map | Map of stores coloured by SPSS cluster, filter by store type |
| 4. Forecast | Actual vs predicted price per item, error by item |
| 5. Price spikes | Table and timeline of flagged weeks, filter by item/state |

Tip: keep one accent colour, and put the business question as the title of each page.
