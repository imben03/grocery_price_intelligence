-- Analysis-ready tables. Focus items only, flagged outliers left out.
--
-- The heavy aggregations group by integer codes only; item and store names
-- are joined back afterwards. Grouping 45M rows by long text columns was
-- what pushed memory use too high on a laptop.

DROP VIEW IF EXISTS marts.v_focus_prices;  -- replaced by the table below

-- Lean base table that every mart below starts from.
CREATE OR REPLACE TABLE marts.focus_prices AS
SELECT
    f.date,
    d.week_start,
    d.month_start,
    f.item_code,
    f.premise_code,
    p.state,
    f.price
FROM warehouse.fact_price f
JOIN warehouse.dim_item    i USING (item_code)
JOIN warehouse.dim_premise p USING (premise_code)
JOIN warehouse.dim_date    d USING (date)
WHERE i.is_focus_item AND NOT f.is_outlier;


-- Weekly price per item and state: forecasting and Power BI trends
CREATE OR REPLACE TABLE marts.item_week_state AS
WITH weekly AS (
    SELECT
        week_start,
        item_code,
        state,
        median(price)                AS median_price,
        avg(price)                   AS avg_price,
        count(DISTINCT premise_code) AS n_premises,
        count(*)                     AS n_obs
    FROM marts.focus_prices
    GROUP BY week_start, item_code, state
)
SELECT
    w.week_start,
    w.item_code,
    i.item_name,
    i.unit,
    w.state,
    w.median_price,
    w.avg_price,
    w.n_premises,
    w.n_obs
FROM weekly w
JOIN warehouse.dim_item i USING (item_code);


-- Weekly price per item and store: the SAS input
CREATE OR REPLACE TABLE marts.item_week_premise AS
WITH weekly AS (
    SELECT
        week_start,
        item_code,
        premise_code,
        avg(price) AS avg_price,
        count(*)   AS n_obs
    FROM marts.focus_prices
    GROUP BY week_start, item_code, premise_code
)
SELECT
    w.week_start,
    w.item_code,
    i.item_name,
    i.unit,
    w.premise_code,
    p.premise_type,
    p.chain,
    p.state,
    p.district,
    w.avg_price,
    w.n_obs
FROM weekly w
JOIN warehouse.dim_item    i USING (item_code)
JOIN warehouse.dim_premise p USING (premise_code);


-- Store price index. 100 is the national median for the same item and week,
-- so 95 means a store is typically 5% cheaper.
CREATE OR REPLACE TABLE marts.premise_price_index AS
WITH national AS (
    SELECT week_start, item_code, median(avg_price) AS national_median
    FROM marts.item_week_premise
    GROUP BY ALL
),
relative AS (
    SELECT
        w.*,
        100 * w.avg_price / n.national_median AS rel_price
    FROM marts.item_week_premise w
    JOIN national n USING (week_start, item_code)
)
SELECT
    premise_code,
    any_value(premise_type) AS premise_type,
    any_value(chain)        AS chain,
    any_value(state)        AS state,
    any_value(district)     AS district,
    avg(rel_price)          AS price_index,
    stddev_samp(rel_price)  AS price_index_volatility,
    -- share of item-weeks at least 10% under the national median
    avg(CASE WHEN rel_price <= 90 THEN 1 ELSE 0 END) AS share_deep_discount,
    count(DISTINCT item_code)  AS n_items,
    count(DISTINCT week_start) AS n_weeks,
    count(*)                   AS n_item_weeks
FROM relative
GROUP BY premise_code
HAVING count(*) >= 20;  -- too few observations to say anything useful


-- Month-on-month change per item and state, for the monthly movers post
CREATE OR REPLACE TABLE marts.item_month_change AS
WITH monthly AS (
    SELECT month_start, item_code, state, median(price) AS median_price
    FROM marts.focus_prices
    GROUP BY month_start, item_code, state
)
SELECT
    m.month_start,
    m.item_code,
    i.item_name,
    i.unit,
    m.state,
    m.median_price,
    lag(m.median_price) OVER w AS prev_median_price,
    100 * (m.median_price / lag(m.median_price) OVER w - 1) AS pct_change_mom
FROM monthly m
JOIN warehouse.dim_item i USING (item_code)
WINDOW w AS (PARTITION BY m.item_code, m.state ORDER BY m.month_start);


-- Weekly price index per chain, for the Power BI chain comparison
CREATE OR REPLACE TABLE marts.chain_week_index AS
WITH national AS (
    SELECT week_start, item_code, median(avg_price) AS national_median
    FROM marts.item_week_premise
    GROUP BY ALL
)
SELECT
    w.week_start,
    w.chain,
    avg(100 * w.avg_price / n.national_median) AS price_index,
    count(DISTINCT w.premise_code)             AS n_premises
FROM marts.item_week_premise w
JOIN national n USING (week_start, item_code)
GROUP BY ALL;
