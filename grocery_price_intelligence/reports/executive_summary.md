# Executive Summary: Malaysian Grocery Price Intelligence
_One page. Recommendation first. Fill in after the analysis._

## Recommendation
<!-- One or two sentences a manager can act on. Example: -->
Shoppers in [state] can save about **RM __ per month** on a standard family basket by buying at [chain] instead of [chain]. Retailers should watch [item], which our model expects to rise **__%** in the next 4 weeks.

## What we found
1. **Price gaps are real.** [Chain] is __% cheaper than the national median; [store type] is significantly cheaper than [store type] (ANOVA, p = __).
2. **Stores fall into 4 pricing types:** [names], which matters for where to shop and for competitor benchmarking.
3. **Prices can be forecast.** The model predicts 4-week-ahead prices with __% average error, __% better than assuming prices stay flat.
4. **Spikes can be caught early.** __ unusual price jumps were flagged last quarter, mostly in [item group].

## Data and method (one paragraph)
PriceCatcher daily prices (DOSM/KPDN, __ million records, [months]) plus weekly fuel prices. SQL warehouse in DuckDB, cleaning in SAS, statistical tests and clustering in SPSS, forecasting with LightGBM, spike detection with Isolation Forest.

## Limitations
Selected stores and items only; unit differences between packs; not a measure of inflation.

## Next steps
- Add promotions / festive-season effects (Hari Raya, Chinese New Year)
- Send a monthly email alert for the biggest price movers
