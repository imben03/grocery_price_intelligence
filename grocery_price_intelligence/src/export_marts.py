"""Export marts for SAS, SPSS, Power BI and the GitHub sample folder.

Usage:
    python -m src.export_marts

Writes:
    data/interim/sas_input.csv                 -> upload to SAS OnDemand
    data/processed/spss_premise_features.csv   -> open in SPSS
    data/processed/*.parquet                   -> Power BI (Get Data > Parquet)
    data/sample/*.csv                          -> small files pushed to GitHub
"""
from __future__ import annotations

from src.utils.config import project_path
from src.utils.db import connect

POWER_BI_TABLES = [
    "item_week_state",
    "premise_price_index",
    "item_month_change",
    "chain_week_index",
]


def main() -> None:
    interim = project_path("interim")
    processed = project_path("processed")
    sample = project_path("sample")

    with connect(read_only=True) as con:
        # SAS: store-level weekly prices (focus items only, already small)
        con.execute(
            f"COPY marts.item_week_premise TO '{(interim / 'sas_input.csv').as_posix()}' (HEADER)"
        )
        print("  data/interim/sas_input.csv")

        # SPSS: one row per store with pricing features
        con.execute(
            f"COPY marts.premise_price_index TO "
            f"'{(processed / 'spss_premise_features.csv').as_posix()}' (HEADER)"
        )
        print("  data/processed/spss_premise_features.csv")

        # Power BI: Parquet keeps data types and loads fast
        for table in POWER_BI_TABLES:
            dest = processed / f"{table}.parquet"
            con.execute(f"COPY marts.{table} TO '{dest.as_posix()}' (FORMAT PARQUET)")
            print(f"  data/processed/{table}.parquet")

        # GitHub sample: last 8 weeks + latest month movers (small CSVs)
        con.execute(f"""
            COPY (
                SELECT * FROM marts.item_week_state
                WHERE week_start >= (SELECT max(week_start) FROM marts.item_week_state) - INTERVAL 7 WEEK
                ORDER BY week_start, item_name, state
            ) TO '{(sample / 'item_week_state_last8w.csv').as_posix()}' (HEADER)
        """)
        con.execute(f"""
            COPY (
                SELECT * FROM marts.item_month_change
                WHERE month_start = (SELECT max(month_start) FROM marts.item_month_change)
                  AND pct_change_mom IS NOT NULL
                ORDER BY abs(pct_change_mom) DESC
            ) TO '{(sample / 'latest_month_movers.csv').as_posix()}' (HEADER)
        """)
        print("  data/sample/ (2 small CSVs for GitHub)")


if __name__ == "__main__":
    main()
