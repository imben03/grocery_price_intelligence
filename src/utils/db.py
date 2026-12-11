"""Small helpers around the DuckDB warehouse file."""

import logging
from collections.abc import Mapping
from pathlib import Path

import duckdb
import pandas as pd

from src.utils.config import PROJECT_ROOT, load_settings, project_path

log = logging.getLogger(__name__)


def connect(read_only: bool = False) -> duckdb.DuckDBPyConnection:
    """Open the warehouse with a memory cap and a spill folder.

    Without a cap DuckDB aims for most of the machine's RAM, and on a laptop
    with a browser and notebooks open the OS refuses the allocation. With a
    cap it writes intermediate results to temp_directory instead.
    """
    settings = load_settings().get("duckdb", {})
    config = {
        "memory_limit": str(settings.get("memory_limit", "3GB")),
        "threads": int(settings.get("threads", 4)),
        "temp_directory": project_path("tmp").as_posix(),
        # Results don't need to keep input order, and tracking it costs memory.
        "preserve_insertion_order": False,
    }
    return duckdb.connect(str(project_path("warehouse")), read_only=read_only, config=config)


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
