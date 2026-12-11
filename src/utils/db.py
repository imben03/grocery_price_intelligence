"""Small helpers around the DuckDB warehouse file."""

import logging
from collections.abc import Mapping
from pathlib import Path

import duckdb
import pandas as pd

from src.utils.config import PROJECT_ROOT, project_path

log = logging.getLogger(__name__)


def connect(read_only: bool = False) -> duckdb.DuckDBPyConnection:
    return duckdb.connect(str(project_path("warehouse")), read_only=read_only)


def run_sql_file(
    con: duckdb.DuckDBPyConnection,
    sql_file: Path,
    params: Mapping[str, str] | None = None,
) -> None:
    """Execute every statement in a .sql script.

    ``{name}`` placeholders are filled from ``params``. DuckDB can't bind a
    file path inside read_parquet(), so this is plain string substitution.
    Only values from our own config ever go in here.
    """
    sql = sql_file.read_text(encoding="utf-8")
    if params:
        sql = sql.format_map(params)
    con.execute(sql)
    log.info("ran %s", sql_file.relative_to(PROJECT_ROOT).as_posix())


def query(sql: str) -> pd.DataFrame:
    """Run a read-only query and return a DataFrame. Mostly for notebooks."""
    with connect(read_only=True) as con:
        return con.execute(sql).df()
