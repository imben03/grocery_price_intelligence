/* 02_clean.sas
   Data management: duplicates, unit standardisation, outliers.
   Input : gpi.raw_weekly   (from 01_import.sas)
   Output: gpi.clean_weekly */

%let home = ~/gpi;
libname gpi "&home";

/* 1. Remove exact duplicate rows */
proc sort data=gpi.raw_weekly out=work.dedup nodupkey dupout=work.dups;
    by item_code premise_code week_start;
run;

title "Duplicate rows removed";
proc sql;
    select count(*) as n_duplicates from work.dups;
quit;
title;

/* 2. Standardise units.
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

/* 3. Outliers: Tukey's far-out fences, per item and state.
   A price is flagged if it lies more than 3 x IQR outside the middle 50%
   of prices for the same item in the same state. Fences are per state
   because prices legitimately differ (e.g. Sabah vs Selangor).
   Price-controlled items can have an IQR of zero, which would flag every
   small deviation, so the IQR is floored at 5% of the median. */
%let fence_k   = 3;
%let iqr_floor = 0.05;

proc means data=work.std_units noprint nway;
    class item_code state;
    var price_per_std_unit;
    output out=work.item_stats(drop=_type_ _freq_)
           median=med_price q1=q1_price q3=q3_price;
run;

data work.item_fences;
    set work.item_stats;
    iqr = max(q3_price - q1_price, &iqr_floor * med_price);
    lower_fence = q1_price - &fence_k * iqr;
    upper_fence = q3_price + &fence_k * iqr;
run;

proc sql;
    create table gpi.clean_weekly as
    select a.*,
           b.med_price,
           b.lower_fence,
           b.upper_fence,
           case when a.price_per_std_unit < b.lower_fence
                  or a.price_per_std_unit > b.upper_fence
                then 1 else 0 end as outlier_flag
    from work.std_units a
    left join work.item_fences b
      on a.item_code = b.item_code
     and a.state = b.state;
quit;

title "Outlier share by item (top 20)";
proc sql outobs=20;
    select item_name,
           count(*) as n_rows,
           sum(outlier_flag) as n_outliers,
           mean(outlier_flag) format=percent8.2 as pct_outliers
    from gpi.clean_weekly
    group by item_name
    order by pct_outliers desc;
quit;
title;

title "Outlier share overall and by store type";
proc sql;
    select premise_type,
           count(*) as n_rows,
           mean(outlier_flag) format=percent8.2 as pct_outliers
    from gpi.clean_weekly
    group by premise_type
    order by pct_outliers desc;
quit;
title;
