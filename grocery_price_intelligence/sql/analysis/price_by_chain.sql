-- ============================================================
-- analysis/price_by_chain.sql
-- Which chains are cheapest, overall and per state?
-- Run in a notebook:  query(open('../sql/analysis/price_by_chain.sql').read())
-- ============================================================

SELECT
    chain,
    state,
    count(*)                         AS n_stores,
    round(avg(price_index), 1)       AS avg_price_index,
    round(median(price_index), 1)    AS median_price_index,
    round(avg(share_deep_discount) * 100, 1) AS pct_deep_discount_weeks,
    rank() OVER (PARTITION BY state ORDER BY avg(price_index)) AS rank_in_state
FROM marts.premise_price_index
GROUP BY chain, state
HAVING count(*) >= 3
ORDER BY state, rank_in_state;
