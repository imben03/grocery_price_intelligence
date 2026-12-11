"""DuckDB helpers: connect to the warehouse and run SQL files."""
from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd

from src.utils.config import PROJECT_ROOT, project_path


def connect(read_only: bool = False) -> duckdb.DuckDBPyConnection:
    """Open (or create) the DuckDB warehouse file."""
    return duckdb.connect(str(project_path("warehouse")), read_only=read_only)


def run_sql_file(con: duckdb.DuckDBPyConnection, sql_file: Path, params: dict | None = None) -> None:
    """Run every statement in a .sql file.

    Placeholders written as {name} in the SQL are filled from `params`
    (used for file paths, which DuckDB can't take as bound parameters).
    """
    sql = Path(sql_file).read_text(encoding="utf-8")
    if params:
        sql = sql.format(**params)
    con.execute(sql)
    print(f"  ran {Path(sql_file).relative_to(PROJECT_ROOT)}")


def query(sql: str) -> pd.DataFrame:
    """Quick read-only query that returns a DataFrame. Handy in notebooks."""
    with connect(read_only=True) as con:
        return con.execute(sql).df()
