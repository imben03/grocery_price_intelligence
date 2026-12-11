-- Analysis-ready tables. Focus items only, flagged outliers left out.

-- Every mart below starts from this view.
CREATE OR REPLACE VIEW marts.v_focus_prices AS
SELECT
    f.date,
    d.week_start,
    d.month_start,
    f.item_code,
    i.item_name,
    i.unit,
    i.item_category,
    f.premise_code,
    p.premise_name,
    p.premise_type,
    p.chain,
    p.state,
    p.district,
    f.price
FROM warehouse.fact_price f
JOIN warehouse.dim_item    i USING (item_code)
JOIN warehouse.dim_premise p USING (premise_code)
JOIN warehouse.dim_date    d USING (date)
WHERE i.is_focus_item AND NOT f.is_outlier;


-- Weekly price per item and state: forecasting and Power BI trends
CREATE OR REPLACE TABLE marts.item_week_state AS
SELECT
    week_start,
    item_code,
    item_name,
    unit,
    state,
    median(price)               AS median_price,
    avg(price)                  AS avg_price,
    count(DISTINCT premise_code) AS n_premises,
    count(*)                    AS n_obs
FROM marts.v_focus_prices
GROUP BY ALL;


-- Weekly price per item and store: the SAS input
CREATE OR REPLACE TABLE marts.item_week_premise AS
SELECT
    week_start,
    item_code,
    item_name,
    unit,
    premise_code,
    premise_type,
    chain,
    state,
    district,
    avg(price) AS avg_price,
    count(*)   AS n_obs
FROM marts.v_focus_prices
GROUP BY ALL;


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
    SELECT month_start, item_code, item_name, unit, state,
           median(price) AS median_price
    FROM marts.v_focus_prices
    GROUP BY ALL
)
SELECT
    *,
    lag(median_price) OVER w AS prev_median_price,
    100 * (median_price / lag(median_price) OVER w - 1) AS pct_change_mom
FROM monthly
WINDOW w AS (PARTITION BY item_code, state ORDER BY month_start);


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
