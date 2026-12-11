# Getting started (your working guide, not for the portfolio)

## 1. Set up VS Code (once)
1. Unzip the project to a simple path, e.g. `C:\projects\grocery-price-intelligence`
   (the SPSS syntax uses this path; change it there if yours differs).
2. VS Code → **File → Open Folder** → pick the project folder.
3. Install the recommended extensions when VS Code asks (Python, Jupyter, SAS, SQLTools).
4. Open a terminal (**Ctrl + `**) and run:
   ```bash
   python -m venv .venv
   .venv\Scripts\activate          # Mac/Linux: source .venv/bin/activate
   pip install -r requirements.txt
   ```
5. Open any notebook → top right **Select Kernel** → choose `.venv`.

## 2. Work through the project in this order
| Week | Step | Where | Command / file |
|---|---|---|---|
| 1 | Download data | Terminal | `python run_pipeline.py` |
| 1 | Look at the data, pick items | Jupyter | `notebooks/01_data_overview.ipynb` → edit `config/settings.yaml` |
| 1 | Rebuild with your items | Terminal | `python run_pipeline.py --skip-download` |
| 2 | Check data quality | Jupyter | `notebooks/02_sql_quality_checks.ipynb` |
| 2–3 | Clean and standardise | SAS OnDemand | upload `data/interim/sas_input.csv`, run `sas/01`→`03`, download `sas_clean_weekly.csv` into `data/interim/` |
| 3 | Load SAS output back | Terminal | `python run_pipeline.py --skip-download` |
| 3–4 | ANOVA and clustering | SPSS | `spss/01_anova_store_type.sps`, `spss/02_cluster_stores.sps` |
| 4 | Explore | Jupyter | `notebooks/03_eda.ipynb` |
| 5 | Features + forecast | Jupyter | `notebooks/04`, `05` |
| 6 | Spike detection | Jupyter | `notebooks/06` |
| 7 | Dashboard | Power BI | see `dashboard/README.md` |
| 8 | Write-up | VS Code | `notebooks/07`, `README.md`, `reports/executive_summary.md` |

## 3. Put it on GitHub
```bash
git init
git add .
git commit -m "Project scaffold"
git branch -M main
git remote add origin https://github.com/<your-username>/grocery-price-intelligence.git
git push -u origin main
```
The monthly refresh (`.github/workflows/monthly_refresh.yml`) then runs on its own.
Start it once by hand: GitHub → **Actions → Monthly data refresh → Run workflow**.

## 4. Habits that make the repo look professional
- Commit after each step with a clear message (`Add SAS unit standardisation`).
- Before committing a notebook, **Restart & Run All** so outputs are in order.
- Move code you reuse from notebooks into `src/`.
- Never commit anything in `data/raw`, `data/processed` or `models/` (already in `.gitignore`).

## 5. Things to check on your first run
- Column names in the lookup tables (notebook 01). If DOSM renamed any,
  update `sql/03_build_warehouse.sql`.
- Fuel price columns (notebook 04). If they differ, update `load_fuel_weekly()`
  in `src/features/build_features.py`.
- Item units (`proc freq` in `sas/02_clean.sas`). Extend the unit rules to fit.
