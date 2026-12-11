"""Fetch fuel prices and exchange rates from the data.gov.my catalogue API.

    python -m src.ingest.fetch_datagovmy

API reference: https://developer.data.gov.my/static-api/data-catalogue
"""

import logging

import pandas as pd
import requests

from src.utils.config import load_settings, project_path
from src.utils.http import TIMEOUT_SECONDS, make_session
from src.utils.log import configure_logging

log = logging.getLogger(__name__)

# Both datasets are a few thousand rows, well under this limit.
ROW_LIMIT = 50_000


def fetch_dataset(session: requests.Session, api_url: str, dataset_id: str) -> pd.DataFrame:
    resp = session.get(
        api_url,
        params={"id": dataset_id, "limit": ROW_LIMIT},
        timeout=TIMEOUT_SECONDS,
    )
    resp.raise_for_status()

    df = pd.DataFrame(resp.json())
    if "date" in df.columns:
        df["date"] = pd.to_datetime(df["date"])
    return df


def main() -> None:
    sources = load_settings()["sources"]
    raw_dir = project_path("raw")
    session = make_session()

    for dataset_id in (sources["fuel_dataset_id"], sources["fx_dataset_id"]):
        df = fetch_dataset(session, sources["datagovmy_api"], dataset_id)
        df.to_parquet(raw_dir / f"{dataset_id}.parquet", index=False)
        log.info("saved %s: %s rows, columns %s", dataset_id, f"{len(df):,}", list(df.columns))


if __name__ == "__main__":
    configure_logging()
    main()
