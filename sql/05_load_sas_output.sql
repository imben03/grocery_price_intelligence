-- Bring the cleaned weekly panel from sas/03_weekly_panel.sas back in.
-- Only runs when data/interim/sas_clean_weekly.csv exists.

CREATE OR REPLACE TABLE marts.sas_clean_weekly AS
SELECT *
FROM read_csv_auto('{interim}/sas_clean_weekly.csv', header = true);
