-- Star schema: fact_price plus item, premise and date dimensions.
-- {item_regex} and {exclude_regex} come from item_keywords and
-- item_exclude_keywords in config/settings.yaml.
-- Lookup column names follow DOSM's tables; if they rename one, fix it here.

-- dim_item
CREATE OR REPLACE TABLE warehouse.dim_item AS
SELECT
    CAST(item_code AS INTEGER) AS item_code,
    item                       AS item_name,
    unit,
    item_group,
    item_category,
    regexp_matches(upper(item), '{item_regex}')
        AND NOT regexp_matches(upper(item), '{exclude_regex}') AS is_focus_item
FROM staging.lookup_item
WHERE item_code IS NOT NULL AND item_code <> -1;

-- dim_premise
CREATE OR REPLACE TABLE warehouse.dim_premise AS
SELECT
    CAST(premise_code AS INTEGER) AS premise_code,
    premise                       AS premise_name,
    address,
    premise_type,
    state,
    district,
    -- Chain from the store name; extend as you find more chains
    CASE
        WHEN upper(premise) LIKE '%LOTUS%'       THEN 'LOTUS''S'
        WHEN upper(premise) LIKE '%AEON BIG%'    THEN 'AEON BIG'
        WHEN upper(premise) LIKE '%AEON%'        THEN 'AEON'
        WHEN upper(premise) LIKE '%MYDIN%'       THEN 'MYDIN'
        WHEN upper(premise) LIKE '%ECONSAVE%'    THEN 'ECONSAVE'
        WHEN upper(premise) LIKE '%99 SPEEDMART%' THEN '99 SPEEDMART'
        WHEN upper(premise) LIKE '%GIANT%'       THEN 'GIANT'
        WHEN upper(premise) LIKE '%JAYA GROCER%' THEN 'JAYA GROCER'
        WHEN upper(premise) LIKE '%NSK%'         THEN 'NSK'
        WHEN upper(premise) LIKE '%TF VALUE%'    THEN 'TF VALUE-MART'
        ELSE 'INDEPENDENT / OTHER'
    END AS chain
FROM staging.lookup_premise
WHERE premise_code IS NOT NULL AND premise_code <> -1;

-- fact_price
-- Drops exact duplicates and non-positive prices. Likely typos (over 5x or
-- under a fifth of the item's median) are flagged rather than deleted, so
-- the decision stays visible downstream.
CREATE OR REPLACE TABLE warehouse.fact_price AS
WITH clean AS (
    SELECT DISTINCT date, premise_code, item_code, price
    FROM staging.prices
    WHERE price IS NOT NULL AND price > 0
),
item_median AS (
    SELECT item_code, median(price) AS median_price
    FROM clean
    GROUP BY item_code
)
SELECT
    c.date,
    c.premise_code,
    c.item_code,
    c.price,
    (c.price > 5 * m.median_price OR c.price < 0.2 * m.median_price) AS is_outlier
FROM clean c
JOIN item_median m USING (item_code);

-- dim_date
CREATE OR REPLACE TABLE warehouse.dim_date AS
SELECT
    CAST(d AS DATE)                    AS date,
    CAST(date_trunc('week', d) AS DATE)  AS week_start,
    CAST(date_trunc('month', d) AS DATE) AS month_start,
    year(d)    AS year,
    month(d)   AS month,
    dayofweek(d) AS day_of_week   -- 0 = Sunday
FROM range(
    (SELECT CAST(min(date) AS TIMESTAMP) FROM warehouse.fact_price),
    (SELECT CAST(max(date) AS TIMESTAMP) FROM warehouse.fact_price) + INTERVAL 1 DAY,
    INTERVAL 1 DAY
) AS t(d);
