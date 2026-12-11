-- Three layers, raw to analysis-ready:
--   staging    raw files loaded as they are
--   warehouse  cleaned star schema
--   marts      small tables for SAS, SPSS, ML and Power BI

CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS warehouse;
CREATE SCHEMA IF NOT EXISTS marts;
