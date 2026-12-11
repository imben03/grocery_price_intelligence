"""Download PriceCatcher price files and lookup tables from data.gov.my.

    python -m src.ingest.download_pricecatcher [--refresh]

Months already on disk are skipped, except the current and previous month.
DOSM keeps appending days to those, so a copy saved early on is incomplete.
"""

import argparse
import logging
from datetime import date
from pathlib import Path

import pandas as pd
import requests

from src.utils.config import load_settings, project_path
from src.utils.http import TIMEOUT_SECONDS, make_session
from src.utils.log import configure_logging

log = logging.getLogger(__name__)

CHUNK_SIZE = 1 << 20  # 1 MiB


def months_between(start: str, end: str, today: date | None = None) -> list[str]:
    """'YYYY-MM' strings from start to end inclusive, never past the current month."""
    last = min(pd.Period(end, freq="M"), pd.Period(today or date.today(), freq="M"))
    return [str(p) for p in pd.period_range(start, last, freq="M")]


def months_to_refresh(today: date | None = None) -> set[str]:
    this_month = pd.Period(today or date.today(), freq="M")
    return {str(this_month), str(this_month - 1)}


def download(session: requests.Session, url: str, dest: Path) -> bool:
    """Stream ``url`` to ``dest``. Returns False if the file isn't published yet."""
    with session.get(url, stream=True, timeout=TIMEOUT_SECONDS) as resp:
        if resp.status_code == 404:
            log.warning("not published yet: %s", url)
            return False
        resp.raise_for_status()

        # Write to a temp name first so a dropped connection never leaves
        # a half-written file that looks complete.
        partial = dest.with_name(dest.name + ".part")
        with partial.open("wb") as fh:
            for chunk in resp.iter_content(CHUNK_SIZE):
                fh.write(chunk)
        partial.replace(dest)

    log.info("saved %s (%.1f MB)", dest.name, dest.stat().st_size / CHUNK_SIZE)
    return True


def main(refresh: bool = False) -> None:
    cfg = load_settings()
    sources = cfg["sources"]
    raw_dir = project_path("raw")
    session = make_session()

    download(session, sources["lookup_item_url"], raw_dir / "lookup_item.parquet")
    download(session, sources["lookup_premise_url"], raw_dir / "lookup_premise.parquet")

    always_refresh = months_to_refresh()
    for month in months_between(cfg["start_month"], cfg["end_month"]):
        dest = raw_dir / f"pricecatcher_{month}.parquet"
        if dest.exists() and not refresh and month not in always_refresh:
            log.debug("already have %s", dest.name)
            continue
        download(session, sources["pricecatcher_url"].format(month=month), dest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Download PriceCatcher files.")
    parser.add_argument("--refresh", action="store_true", help="re-download every month")
    args = parser.parse_args()

    configure_logging()
    main(refresh=args.refresh)
