"""Build the DuckDB warehouse and marts from the files in data/raw.

    python -m src.warehouse

Runs sql/01-04 in order, then sql/05 if the SAS output has been saved
to data/interim.
"""

import logging
import re
from collections.abc import Iterable

from src.utils.config import load_settings, project_path
from src.utils.db import connect, run_sql_file
from src.utils.log import configure_logging

log = logging.getLogger(__name__)

BUILD_SCRIPTS = (
    "01_create_schema.sql",
    "02_load_staging.sql",
    "03_build_warehouse.sql",
    "04_build_marts.sql",
)
SAS_OUTPUT_FILE = "sas_clean_weekly.csv"

_REGEX_SPECIAL = re.compile(r"([.^$*+?()\[\]{}|\\])")


MATCH_ALL = ".*"
MATCH_NOTHING = "$^"  # item names are never empty, so this never matches


def item_pattern(keywords: Iterable[str], if_empty: str = MATCH_ALL) -> str:
    """Regex that matches any of the keywords, safe inside a SQL string literal.

    re.escape() isn't used because it also escapes spaces, and DuckDB's regex
    engine (RE2) rejects an escaped space.
    """
    parts = [_REGEX_SPECIAL.sub(r"\\\1", kw.strip().upper()) for kw in keywords if kw.strip()]
    if not parts:
        return if_empty
    return "|".join(parts).replace("'", "''")


def build() -> int:
    """Build every layer and return the number of rows in fact_price."""
    cfg = load_settings()
    sql_dir = project_path("sql")
    interim_dir = project_path("interim")
    params = {
        "raw": project_path("raw").as_posix(),
        "interim": interim_dir.as_posix(),
        "item_regex": item_pattern(cfg.get("item_keywords") or []),
        "exclude_regex": item_pattern(cfg.get("item_exclude_keywords") or [], MATCH_NOTHING),
    }

    with connect() as con:
        for script in BUILD_SCRIPTS:
            run_sql_file(con, sql_dir / script, params)

        if (interim_dir / SAS_OUTPUT_FILE).exists():
            run_sql_file(con, sql_dir / "05_load_sas_output.sql", params)
        else:
            log.info("no SAS output yet, skipping 05_load_sas_output.sql")

        rows = con.execute("SELECT count(*) FROM warehouse.fact_price").fetchone()[0]

    log.info("fact_price: %s rows", f"{rows:,}")
    return rows


if __name__ == "__main__":
    configure_logging()
    build()
