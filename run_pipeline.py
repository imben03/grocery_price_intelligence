"""Run the whole data pipeline from the project root.

    python run_pipeline.py                  # download + build + export
    python run_pipeline.py --skip-download  # rebuild from files already in data/raw

Steps
    1. Download PriceCatcher + lookups           (src/ingest)
    2. Fetch fuel prices + exchange rates        (src/ingest)
    3. Build warehouse and marts in DuckDB       (sql/01-04)
    4. Load SAS output, if you've produced it    (sql/05)
    5. Export files for SAS, SPSS, Power BI      (src/export_marts.py)

SAS and SPSS steps are done by hand in those tools (see sas/ and spss/).
"""
from __future__ import annotations

import argparse
import re

from src.export_marts import main as export_marts
from src.ingest.download_pricecatcher import main as download_pricecatcher
from src.ingest.fetch_datagovmy import main as fetch_datagovmy
from src.utils.config import load_settings, project_path
from src.utils.db import connect, run_sql_file

BUILD_FILES = [
    "01_create_schema.sql",
    "02_load_staging.sql",
    "03_build_warehouse.sql",
    "04_build_marts.sql",
]


def item_regex(keywords: list[str]) -> str:
    """['BERAS', 'TELUR'] -> 'BERAS|TELUR'; empty list -> match everything."""
    if not keywords:
        return ".*"
    # Escape regex symbols but leave spaces alone (DuckDB's regex engine
    # rejects an escaped space)
    escaped = [re.sub(r"([.^$*+?()\[\]{}|\\])", r"\\\1", k.upper()) for k in keywords]
    return "|".join(escaped).replace("'", "''")


def build_warehouse() -> None:
    settings = load_settings()
    sql_dir = project_path("sql")
    params = {
        "raw": project_path("raw").as_posix(),
        "interim": project_path("interim").as_posix(),
        "item_regex": item_regex(settings.get("item_keywords") or []),
    }
    with connect() as con:
        for name in BUILD_FILES:
            run_sql_file(con, sql_dir / name, params)

        sas_file = project_path("interim") / "sas_clean_weekly.csv"
        if sas_file.exists():
            run_sql_file(con, sql_dir / "05_load_sas_output.sql", params)
        else:
            print("  (no SAS output yet - skipping 05_load_sas_output.sql)")

        n = con.execute("SELECT count(*) FROM warehouse.fact_price").fetchone()[0]
        print(f"  fact_price rows: {n:,}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Grocery price pipeline")
    parser.add_argument("--skip-download", action="store_true")
    args = parser.parse_args()

    if not args.skip_download:
        print("[1/5] Downloading PriceCatcher")
        download_pricecatcher()
        print("[2/5] Fetching fuel prices and exchange rates")
        fetch_datagovmy()
    print("[3-4/5] Building warehouse and marts")
    build_warehouse()
    print("[5/5] Exporting files")
    export_marts()
    print("Done.")


if __name__ == "__main__":
    main()
