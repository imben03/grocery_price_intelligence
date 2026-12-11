"""Run the data pipeline end to end.

    python run_pipeline.py                  # download, build, export
    python run_pipeline.py --skip-download  # rebuild from what's already in data/raw
    python run_pipeline.py --refresh        # re-download every month first

SAS and SPSS are run by hand between pipeline runs; see GETTING_STARTED.md.
"""

import argparse
import logging

from src import export_marts, warehouse
from src.ingest import download_pricecatcher, fetch_datagovmy
from src.utils.log import configure_logging

log = logging.getLogger("pipeline")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Grocery price data pipeline")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--skip-download", action="store_true", help="use files already in data/raw")
    group.add_argument("--refresh", action="store_true", help="re-download every month")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    configure_logging()

    if not args.skip_download:
        log.info("step 1/3: downloading source data")
        download_pricecatcher.main(refresh=args.refresh)
        fetch_datagovmy.main()

    log.info("step 2/3: building warehouse")
    warehouse.build()

    log.info("step 3/3: exporting marts")
    export_marts.main()

    log.info("done")


if __name__ == "__main__":
    main()
