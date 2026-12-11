* Encoding: UTF-8.
* ============================================================
* 02_cluster_stores.sps
* Question: what pricing "personalities" do stores have?
* e.g. always cheap / promo-driven / premium / volatile
*
* Run 01_anova_store_type.sps first (it loads the data and
* creates the coded variables), or re-run its GET DATA block.
* ============================================================.

* Keep stores with enough data.
SELECT IF (n_item_weeks >= 50).
EXECUTE.

* Standardise features so each counts equally (creates Z-variables).
DESCRIPTIVES VARIABLES=price_index price_index_volatility share_deep_discount
  /SAVE
  /STATISTICS=MEAN STDDEV MIN MAX.

* ---- Step 1: hierarchical clustering on a sample to choose k ----.
* Look at the dendrogram / agglomeration schedule for a big jump.
TEMPORARY.
SAMPLE 500 FROM 99999.
CLUSTER Zprice_index Zprice_index_volatility Zshare_deep_discount
  /METHOD WARD
  /MEASURE=SEUCLID
  /PRINT SCHEDULE
  /PLOT DENDROGRAM.

* ---- Step 2: k-means with the chosen k (start with 4) ----.
QUICK CLUSTER Zprice_index Zprice_index_volatility Zshare_deep_discount
  /MISSING=LISTWISE
  /CRITERIA=CLUSTER(4) MXITER(50) CONVERGE(0)
  /METHOD=KMEANS(NOUPDATE)
  /SAVE CLUSTER(price_cluster) DISTANCE(cluster_dist)
  /PRINT INITIAL ANOVA CLUSTER DISTAN.

* ---- Step 3: profile clusters in original units -> name them ----.
MEANS TABLES=price_index price_index_volatility share_deep_discount n_items BY price_cluster
  /CELLS=MEAN COUNT STDDEV.

CROSSTABS
  /TABLES=premise_type BY price_cluster
  /CELLS=COUNT ROW
  /STATISTICS=CHISQ.

* Save stores with their cluster so Python / Power BI can use it.
SAVE TRANSLATE OUTFILE="C:\projects\grocery-price-intelligence\data\processed\store_clusters.csv"
  /TYPE=CSV /ENCODING='UTF8' /FIELDNAMES /REPLACE
  /KEEP=premise_code premise_type chain state district price_index
        price_index_volatility share_deep_discount price_cluster cluster_dist.

OUTPUT EXPORT
  /CONTENTS EXPORT=VISIBLE
  /XLSX DOCUMENTFILE="C:\projects\grocery-price-intelligence\spss\output\02_cluster_results.xlsx".
