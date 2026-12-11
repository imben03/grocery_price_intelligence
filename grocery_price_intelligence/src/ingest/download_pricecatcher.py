"""Download PriceCatcher monthly price files and lookup tables from data.gov.my.

Usage (from the project root):
    python -m src.ingest.download_pricecatcher            # months from settings.yaml
    python -m src.ingest.download_pricecatcher --refresh  # re-download everything

Past months are skipped if already downloaded. The current and previous
months are always re-downloaded because DOSM keeps adding new days to them.
"""
from __future__ import annotations

import argparse
from datetime import date
from pathlib import Path

import pandas as pd
import requests

from src.utils.config import load_settings, project_path

CHUNK = 1024 * 1024  # 1 MB


def month_range(start: str, end: str) -> list[str]:
    """['2025-01', '2025-02', ...] up to end, capped at the current month."""
    today = date.today().strftime("%Y-%m")
    end = min(end, today)
    return [p.strftime("%Y-%m") for p in pd.period_range(start, end, freq="M")]


def download(url: str, dest: Path) -> bool:
    """Stream a file to disk. Returns False if the file isn't published (404)."""
    with requests.get(url, stream=True, timeout=120) as r:
        if r.status_code == 404:
            print(f"  not published yet: {url}")
            return False
        r.raise_for_status()
        tmp = dest.with_suffix(dest.suffix + ".part")
        with open(tmp, "wb") as f:
            for chunk in r.iter_content(CHUNK):
                f.write(chunk)
        tmp.replace(dest)
    size_mb = dest.stat().st_size / CHUNK
    print(f"  saved {dest.name} ({size_mb:.1f} MB)")
    return True


def main(refresh: bool = False) -> None:
    s = load_settings()
    src = s["sources"]
    raw = project_path("raw")
    # Always refresh this month and last month: a file saved early in a
    # month is incomplete, and DOSM keeps adding days to it.
    this_month = pd.Period(date.today(), freq="M")
    always_refresh = {str(this_month), str(this_month - 1)}

    print("Lookup tables")
    download(src["lookup_item_url"], raw / "lookup_item.parquet")
    download(src["lookup_premise_url"], raw / "lookup_premise.parquet")

    print("Monthly price files")
    for month in month_range(s["start_month"], s["end_month"]):
        dest = raw / f"pricecatcher_{month}.parquet"
        if dest.exists() and not refresh and month not in always_refresh:
            print(f"  have {dest.name}")
            continue
        download(src["pricecatcher_url"].format(month=month), dest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true", help="re-download all months")
    main(parser.parse_args().refresh)
