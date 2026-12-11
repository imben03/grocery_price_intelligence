* Encoding: UTF-8.
* 02_cluster_stores.sps
* Question: what pricing "personalities" do stores have?
* e.g. always cheap / promo-driven / premium / volatile
*
* Runs on its own: it loads the data fresh, so re-running it never
* clashes with variables saved by an earlier run.
* If you move the project folder, update the file paths in this script.

GET DATA
  /TYPE=TXT
  /FILE="C:\Users\USER\Downloads\grocery_price_intelligence\data\processed\spss_premise_features.csv"
  /ENCODING='UTF8'
  /DELIMITERS=","
  /QUALIFIER='"'
  /ARRANGEMENT=DELIMITED
  /FIRSTCASE=2
  /VARIABLES=
    premise_code F8.0
    premise_type A40
    chain A40
    state A40
    district A60
    price_index F8.3
    price_index_volatility F8.3
    share_deep_discount F8.4
    n_items F8.0
    n_weeks F8.0
    n_item_weeks F8.0.
EXECUTE.

* Keep stores with enough data.
SELECT IF (n_item_weeks >= 50).
EXECUTE.

* Standardise features so each counts equally (creates Z-variables).
DESCRIPTIVES VARIABLES=price_index price_index_volatility share_deep_discount
  /SAVE
  /STATISTICS=MEAN STDDEV MIN MAX.

* Step 1: hierarchical clustering on a ~20% random sample to choose k.
* Ward on all ~2,500 stores is slow and the dendrogram unreadable.
* Look for the big jump in the Coefficients column of the schedule.
* (SAMPLE n FROM m needs m = the real case count, so a proportion is safer.)
SET SEED=20261211.
TEMPORARY.
SAMPLE .20.
CLUSTER Zprice_index Zprice_index_volatility Zshare_deep_discount
  /METHOD WARD
  /MEASURE=SEUCLID
  /PRINT SCHEDULE
  /PLOT DENDROGRAM.

* Step 2: k-means with the chosen k (start with 4).
QUICK CLUSTER Zprice_index Zprice_index_volatility Zshare_deep_discount
  /MISSING=LISTWISE
  /CRITERIA=CLUSTER(4) MXITER(50) CONVERGE(0)
  /METHOD=KMEANS(NOUPDATE)
  /SAVE CLUSTER(price_cluster) DISTANCE(cluster_dist)
  /PRINT INITIAL ANOVA CLUSTER DISTAN.

* Step 3: profile clusters in original units -> name them.
MEANS TABLES=price_index price_index_volatility share_deep_discount n_items BY price_cluster
  /CELLS=MEAN COUNT STDDEV.

* Borong has only a handful of stores, which leaves expected counts
* below 5 and breaks the chi-square test, so it is left out here.
TEMPORARY.
SELECT IF (premise_type <> "Borong").
CROSSTABS
  /TABLES=premise_type BY price_cluster
  /CELLS=COUNT ROW
  /STATISTICS=CHISQ.

* Save stores with their cluster so Python / Power BI can use it.
SAVE TRANSLATE OUTFILE="C:\Users\USER\Downloads\grocery_price_intelligence\data\processed\store_clusters.csv"
  /TYPE=CSV /ENCODING='UTF8' /FIELDNAMES /REPLACE
  /KEEP=premise_code premise_type chain state district price_index
        price_index_volatility share_deep_discount price_cluster cluster_dist.

OUTPUT EXPORT
  /CONTENTS EXPORT=VISIBLE
  /XLSX DOCUMENTFILE="C:\Users\USER\Downloads\grocery_price_intelligence\spss\output\02_cluster_results.xlsx".
