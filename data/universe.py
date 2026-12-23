"""Step 1 (done after parsing): choose the universe of stocks, reproducibly.

How the 60 stocks are picked (write this in your README too):
  1. Look only at the FIRST year of the window. Using the first year, not today,
     means we pick stocks that existed back then, including ones that were later
     delisted. That reduces survivorship bias (a universe of today's winners).
  2. Keep stocks that traded on >= 90% of those days and averaged at least
     UNIVERSE_MIN_AVG_VALUE rupees traded per day (removes dead stocks).
  3. Rank by average traded value and cut into three equal buckets:
     large / mid / small. Traded value is our size proxy.
  4. Randomly sample the same number from each bucket with a FIXED seed.

Ticker renames are handled first, so one company stays one series.
"""
from __future__ import annotations

import logging

import pandas as pd

from data import config

log = logging.getLogger(__name__)


def ticker_rename_map(map_path=None) -> dict:
    """{OLD: NEW} from data/reference/ticker_map.csv (columns old_ticker,new_ticker,note).
    Used for prices AND for corporate-action symbols, so both agree on one name per company."""
    map_path = map_path or (config.REF_DIR / "ticker_map.csv")
    if not map_path.exists():
        return {}
    m = pd.read_csv(map_path, comment="#")
    if m.empty:
        return {}
    return dict(zip(m["old_ticker"].str.strip().str.upper(),
                    m["new_ticker"].str.strip().str.upper()))


def apply_ticker_map(df: pd.DataFrame, map_path=None) -> pd.DataFrame:
    """Rename old tickers to their new names. Missing file = no renames."""
    rename = ticker_rename_map(map_path)
    if not rename:
        return df
    out = df.copy()
    out["ticker"] = out["ticker"].replace(rename)
    return out


def market_trading_days(df: pd.DataFrame, min_rows: int | None = None) -> pd.DatetimeIndex:
    """A 'market trading day' = a date on which at least min_rows EQ stocks traded.
    Derived from the data itself, so it needs no holiday calendar."""
    min_rows = min_rows or config.MIN_ROWS_FOR_TRADING_DAY
    counts = df.groupby("date").size()
    return pd.DatetimeIndex(counts[counts >= min_rows].index).sort_values()


def select_universe(df: pd.DataFrame, n_per_bucket: int | None = None,
                    seed: int | None = None, min_avg_value: float | None = None,
                    selection_months: int | None = None,
                    min_rows_for_day: int | None = None) -> pd.DataFrame:
    n_per_bucket = n_per_bucket or config.UNIVERSE_N_PER_BUCKET
    seed = config.UNIVERSE_SEED if seed is None else seed
    min_avg_value = (config.UNIVERSE_MIN_AVG_VALUE if min_avg_value is None
                     else min_avg_value)
    selection_months = selection_months or config.UNIVERSE_SELECTION_MONTHS

    days = market_trading_days(df, min_rows_for_day)
    first = days.min()
    window_days = days[days < first + pd.DateOffset(months=selection_months)]
    sel = df[df["date"].isin(window_days)]

    g = sel.groupby("ticker").agg(days_traded=("date", "nunique"),
                                  avg_value=("value", "mean"))
    elig = g[(g["days_traded"] >= 0.9 * len(window_days)) &
             (g["avg_value"] >= min_avg_value)].copy()
    if len(elig) < 3 * n_per_bucket:
        log.warning("Only %d eligible stocks for %d requested", len(elig), 3 * n_per_bucket)

    # rank(method='first') breaks ties so qcut always gets three equal buckets
    elig["bucket"] = pd.qcut(elig["avg_value"].rank(method="first"), 3,
                             labels=["small", "mid", "large"])
    elig = elig.reset_index()
    parts = []
    for bucket in ["large", "mid", "small"]:          # explicit loop: same on every pandas version
        b = elig[elig["bucket"] == bucket]
        parts.append(b.sample(n=min(n_per_bucket, len(b)), random_state=seed))
    picks = pd.concat(parts, ignore_index=True)
    picks["bucket"] = picks["bucket"].astype(str)
    return (picks.sort_values(["bucket", "ticker"])
                 .reset_index(drop=True)[["ticker", "bucket", "avg_value", "days_traded"]])
