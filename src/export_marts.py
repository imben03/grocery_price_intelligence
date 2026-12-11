"""Export marts for SAS, SPSS, Power BI and the GitHub sample folder.

    python -m src.export_marts

data/interim/sas_input.csv               upload to SAS OnDemand
data/processed/spss_premise_features.csv open in SPSS
data/processed/*.parquet                 Power BI (Get Data > Parquet)
data/sample/*.csv                        small files that are committed to GitHub
"""

import logging
from pathlib import Path

import duckdb

from src.utils.config import PROJECT_ROOT, project_path
from src.utils.db import connect
from src.utils.log import configure_logging

log = logging.getLogger(__name__)

POWER_BI_TABLES = (
    "item_week_state",
    "premise_price_index",
    "item_month_change",
    "chain_week_index",
)
SAMPLE_WEEKS = 8

RECENT_WEEKS_SQL = f"""
    SELECT *
    FROM marts.item_week_state
    WHERE week_start > (SELECT max(week_start) FROM marts.item_week_state)
                       - INTERVAL {SAMPLE_WEEKS * 7} DAY
    ORDER BY week_start, item_name, state
"""

LATEST_MOVERS_SQL = """
    SELECT *
    FROM marts.item_month_change
    WHERE month_start = (SELECT max(month_start) FROM marts.item_month_change)
      AND pct_change_mom IS NOT NULL
    ORDER BY abs(pct_change_mom) DESC
"""


def copy_to_file(
    con: duckdb.DuckDBPyConnection, source: str, dest: Path, *, parquet: bool = False
) -> None:
    """COPY a table, or a SELECT wrapped in brackets, to CSV or Parquet."""
    options = "FORMAT PARQUET" if parquet else "HEADER"
    con.execute(f"COPY {source} TO '{dest.as_posix()}' ({options})")
    log.info("wrote %s", dest.relative_to(PROJECT_ROOT).as_posix())


def main() -> None:
    interim_dir = project_path("interim")
    processed_dir = project_path("processed")
    sample_dir = project_path("sample")

    with connect(read_only=True) as con:
        copy_to_file(con, "marts.item_week_premise", interim_dir / "sas_input.csv")
        copy_to_file(con, "marts.premise_price_index", processed_dir / "spss_premise_features.csv")

        for table in POWER_BI_TABLES:
            copy_to_file(con, f"marts.{table}", processed_dir / f"{table}.parquet", parquet=True)

        copy_to_file(
            con, f"({RECENT_WEEKS_SQL})", sample_dir / f"item_week_state_last{SAMPLE_WEEKS}w.csv"
        )
        copy_to_file(con, f"({LATEST_MOVERS_SQL})", sample_dir / "latest_month_movers.csv")


if __name__ == "__main__":
    configure_logging()
    main()
