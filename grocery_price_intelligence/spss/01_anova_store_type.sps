* Encoding: UTF-8.
* ============================================================
* 01_anova_store_type.sps
* Question: are some store types (hypermarket, mini market,
* wet market ...) significantly cheaper than others?
*
* Input : data/processed/spss_premise_features.csv
*         (one row per store, created by python -m src.export_marts)
* Change the path below to where the project sits on your computer.
* ============================================================.

GET DATA
  /TYPE=TXT
  /FILE="C:\projects\grocery-price-intelligence\data\processed\spss_premise_features.csv"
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

* Text categories -> numeric codes with labels (needed for ONEWAY).
AUTORECODE VARIABLES=premise_type state chain
  /INTO premise_type_n state_n chain_n
  /PRINT.

* ---- Descriptives ----.
EXAMINE VARIABLES=price_index BY premise_type_n
  /PLOT BOXPLOT HISTOGRAM NPPLOT
  /STATISTICS DESCRIPTIVES
  /NOTOTAL.

* ---- H1: price index differs by store type ----.
* Welch test is reported in case variances are unequal.
ONEWAY price_index BY premise_type_n
  /STATISTICS DESCRIPTIVES HOMOGENEITY WELCH
  /PLOT MEANS
  /POSTHOC=TUKEY GH ALPHA(0.05).

* ---- H2: store type AND state together (two-way ANOVA) ----.
UNIANOVA price_index BY premise_type_n state_n
  /METHOD=SSTYPE(3)
  /PRINT=ETASQ DESCRIPTIVE HOMOGENEITY
  /EMMEANS=TABLES(premise_type_n)
  /DESIGN=premise_type_n state_n premise_type_n*state_n.

* ---- Non-parametric check (if normality fails) ----.
NPTESTS
  /INDEPENDENT TEST (price_index) GROUP (premise_type_n) KRUSKAL_WALLIS(COMPARE=PAIRWISE).

* Save output for the GitHub repo.
OUTPUT EXPORT
  /CONTENTS EXPORT=VISIBLE
  /XLSX DOCUMENTFILE="C:\projects\grocery-price-intelligence\spss\output\01_anova_results.xlsx".
