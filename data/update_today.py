"""'Add today': fetch every bhavcopy since the last build, then rebuild.

    python -m data.update_today

Rebuilding from the raw folder is deliberate: if a new split appeared, EVERY earlier
adjusted price must be rescaled, and a rebuild does that correctly. Parsing ~1,250
small zips takes about a minute, so this is fine to run daily.
"""
from __future__ import annotations

import logging
from datetime import date, timedelta

import pandas as pd

from data import config
from data.build import run
from data.nse_download import download_range


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    path = config.CLEAN_DIR / "prices_clean.parquet"
    start = (pd.read_parquet(path, columns=["date"])["date"].max().date() + timedelta(days=1)
             if path.exists() else config.START_DATE)
    print(download_range(start, date.today()))
    run()


if __name__ == "__main__":
    main()
