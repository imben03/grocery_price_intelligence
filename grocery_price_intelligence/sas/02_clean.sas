/* ============================================================
   02_clean.sas
   Data management: duplicates, unit standardisation, outliers.
   Input : gpi.raw_weekly   (from 01_import.sas)
   Output: gpi.clean_weekly
   ============================================================ */

%let home = ~/gpi;
libname gpi "&home";

/* ---- 1. Remove exact duplicate rows ---- */
proc sort data=gpi.raw_weekly out=work.dedup nodupkey dupout=work.dups;
    by item_code premise_code week_start;
run;

title "Duplicate rows removed";
proc sql;
    select count(*) as n_duplicates from work.dups;
quit;
title;

/* ---- 2. Standardise units ----
   PriceCatcher units are text such as '1kg', '500g', '10 biji', '1 liter'.
   Convert each price to a price per standard unit (per kg, per litre,
   per piece) so items sold in different pack sizes can be compared.
   Check the unit values with PROC FREQ first and extend the rules. */
proc freq data=work.dedup order=freq;
    tables unit / nocum;
run;

data work.std_units;
    set work.dedup;
    length unit_clean $20 std_unit $10;
    unit_clean = lowcase(compress(unit, ' '));

    qty = input(compress(unit_clean, '.', 'kd'), ?? best12.);   /* the number */
    if missing(qty) or qty <= 0 then qty = 1;

    /* Order matters: weight/volume units are checked before count words,
       and 'kg'/'ml' before 'g'/'l'. Extend after checking PROC FREQ. */
    if index(unit_clean, 'kg')                  then do; std_unit='kg';    std_qty=qty;      end;
    else if prxmatch('/\d+(\.\d+)?g/', unit_clean)  then do; std_unit='kg';    std_qty=qty/1000; end;
    else if index(unit_clean, 'ml')             then do; std_unit='litre'; std_qty=qty/1000; end;
    else if prxmatch('/\d+(\.\d+)?(l|liter|litre)$/', unit_clean)
                                                then do; std_unit='litre'; std_qty=qty;      end;
    else if index(unit_clean, 'biji')
         or index(unit_clean, 'ekor')
         or index(unit_clean, 'pek')
         or index(unit_clean, 'bungkus')        then do; std_unit='piece'; std_qty=qty;      end;
    else do; std_unit='other'; std_qty=1; end;

    price_per_std_unit = avg_price / std_qty;
run;

/* ---- 3. Outliers: flag prices far from the item's median ---- */
proc means data=work.std_units noprint nway;
    class item_code;
    var price_per_std_unit;
    output out=work.item_stats(drop=_type_ _freq_)
           median=med_price p1=p1_price p99=p99_price;
run;

proc sql;
    create table gpi.clean_weekly as
    select a.*,
           b.med_price,
           case when a.price_per_std_unit < b.p1_price
                  or a.price_per_std_unit > b.p99_price
                then 1 else 0 end as outlier_flag
    from work.std_units a
    left join work.item_stats b
      on a.item_code = b.item_code;
quit;

title "Outlier share by item (top 20)";
proc sql outobs=20;
    select item_name, count(*) as n_rows,
           mean(outlier_flag) format=percent8.1 as pct_outliers
    from gpi.clean_weekly
    group by item_name
    order by pct_outliers desc;
quit;
title;
