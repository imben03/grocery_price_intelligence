-- ============================================================
-- 01_create_schema.sql
-- Three layers, from raw to ready-for-analysis:
--   staging   = raw files loaded as-is
--   warehouse = cleaned star schema (facts + dimensions)
--   marts     = small, analysis-ready tables (SAS, SPSS, ML, Power BI)
-- ============================================================

CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS warehouse;
CREATE SCHEMA IF NOT EXISTS marts;
