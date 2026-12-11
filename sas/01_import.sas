/* ============================================================
   01_import.sas
   Import the weekly store-level price file exported by Python.

   Before running (SAS OnDemand for Academics / SAS Studio):
     1. In SAS Studio, create a folder: Files (Home) > gpi
     2. Upload data/interim/sas_input.csv into that folder
   ============================================================ */

%let home = ~/gpi;                 /* change if you used another folder */

libname gpi "&home";

proc import datafile="&home/sas_input.csv"
            out=gpi.raw_weekly
            dbms=csv
            replace;
    getnames=yes;
    guessingrows=max;              /* scan all rows to get types right */
run;

/* Quick checks: structure, row count, missing values */
proc contents data=gpi.raw_weekly varnum;
run;

proc means data=gpi.raw_weekly n nmiss min p25 median p75 max maxdec=2;
    var avg_price n_obs;
run;

proc freq data=gpi.raw_weekly;
    tables premise_type state / nocum;
run;
