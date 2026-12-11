/* ============================================================
   03_weekly_panel.sas
   Build the final weekly panel and export it back to Python.
   Input : gpi.clean_weekly   (from 02_clean.sas)
   Output: sas_clean_weekly.csv -> download it and save as
           data/interim/sas_clean_weekly.csv in the project,
           then run:  python run_pipeline.py --skip-download
   ============================================================ */

%let home = ~/gpi;
libname gpi "&home";

/* Item x state x store-type x week panel, outliers excluded.
   PROC MEANS is used because MEDIAN in PROC SQL works across
   columns, not across rows. Each store has one row per item-week
   (duplicates removed in 02_clean.sas), so N = number of stores. */
proc means data=gpi.clean_weekly(where=(outlier_flag = 0)) noprint nway;
    class week_start item_code item_name std_unit state premise_type;
    var price_per_std_unit;
    output out=gpi.weekly_panel(drop=_type_ _freq_)
           median=median_price_std
           mean=mean_price_std
           n=n_premises;
run;

/* Validation before export */
proc means data=gpi.weekly_panel n nmiss mean min max maxdec=2;
    class premise_type;
    var median_price_std n_premises;
run;

proc export data=gpi.weekly_panel
            outfile="&home/sas_clean_weekly.csv"
            dbms=csv
            replace;
run;
