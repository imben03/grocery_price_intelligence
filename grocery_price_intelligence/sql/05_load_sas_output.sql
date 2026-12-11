-- ============================================================
-- 05_load_sas_output.sql
-- Load the cleaned weekly panel produced by sas/03_weekly_panel.sas
-- back into the warehouse. run_pipeline.py runs this only if the
-- file data/interim/sas_clean_weekly.csv exists.
-- ============================================================

CREATE OR REPLACE TABLE marts.sas_clean_weekly AS
SELECT *
FROM read_csv_auto('{interim}/sas_clean_weekly.csv', header = true);
