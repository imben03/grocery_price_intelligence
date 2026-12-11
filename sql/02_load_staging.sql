-- ============================================================
-- 02_load_staging.sql
-- Load raw Parquet files into staging tables, unchanged.
-- {raw} is filled in by run_pipeline.py with the data/raw path.
-- ============================================================

-- All monthly price files in one table (DuckDB reads the * pattern)
CREATE OR REPLACE TABLE staging.prices AS
SELECT
    CAST(date AS DATE)            AS date,
    CAST(premise_code AS INTEGER) AS premise_code,
    CAST(item_code AS INTEGER)    AS item_code,
    CAST(price AS DOUBLE)         AS price
FROM read_parquet('{raw}/pricecatcher_*.parquet', union_by_name = true);

CREATE OR REPLACE TABLE staging.lookup_item AS
SELECT * FROM read_parquet('{raw}/lookup_item.parquet');

CREATE OR REPLACE TABLE staging.lookup_premise AS
SELECT * FROM read_parquet('{raw}/lookup_premise.parquet');
