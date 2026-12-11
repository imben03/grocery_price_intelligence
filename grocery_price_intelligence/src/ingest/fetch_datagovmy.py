"""Fetch supporting datasets (fuel prices, exchange rates) from the data.gov.my API.

Usage:
    python -m src.ingest.fetch_datagovmy

Saves data/raw/fuelprice.parquet and data/raw/exchangerates.parquet.
API docs: https://developer.data.gov.my/static-api/data-catalogue
"""
from __future__ import annotations

import pandas as pd
import requests

from src.utils.config import load_settings, project_path


def fetch_dataset(api: str, dataset_id: str, limit: int = 50_000) -> pd.DataFrame:
    """Return a whole data.gov.my catalogue dataset as a DataFrame."""
    r = requests.get(api, params={"id": dataset_id, "limit": limit}, timeout=120)
    r.raise_for_status()
    df = pd.DataFrame(r.json())
    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"])
    return df


def main() -> None:
    s = load_settings()["sources"]
    raw = project_path("raw")
    for key in ("fuel_dataset_id", "fx_dataset_id"):
        dataset_id = s[key]
        df = fetch_dataset(s["datagovmy_api"], dataset_id)
        dest = raw / f"{dataset_id}.parquet"
        df.to_parquet(dest, index=False)
        print(f"  saved {dest.name}: {len(df):,} rows, columns = {list(df.columns)}")


if __name__ == "__main__":
    main()
