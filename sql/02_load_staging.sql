-- Raw Parquet files into staging, unchanged apart from column types.
-- {raw} is filled in by src/warehouse.py.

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
