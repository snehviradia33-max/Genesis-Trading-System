"""Orchestrator: raw files -> clean, adjusted, checked table.

    python -m data.build

Steps (each one is a function you can read and test on its own):
  1 parse every raw zip into one table          (parse_bhavcopy)
  2 apply ticker renames                        (universe.apply_ticker_map)
  3 derive market trading days from the data    (universe.market_trading_days)
  4 pick the universe                           (universe.select_universe)
  5 load corporate actions and adjust           (corporate_actions, adjust)
  6 run the sanity checks, log every flag       (checks)
  7 store parquet + export prices.csv (Contract 1) + build_info.json
"""
from __future__ import annotations

import json
import logging
from datetime import datetime, timezone

import pandas as pd

from data import config
from data.adjust import apply_adjustments
from data.checks import run_checks
from data.corporate_actions import load_actions
from data.parse_bhavcopy import CANON, parse_all
from data.universe import apply_ticker_map, market_trading_days, select_universe

log = logging.getLogger(__name__)


def export_prices_csv(clean: pd.DataFrame, path=None) -> None:
    """Contract 1: date,ticker,open,high,low,close,volume (adjusted values)."""
    path = path or (config.CLEAN_DIR / "prices.csv")
    out = clean[CANON].copy()
    out["date"] = out["date"].dt.strftime("%Y-%m-%d")      # ISO dates
    out.to_csv(path, index=False)


def run(**universe_kwargs) -> pd.DataFrame:
    for d in (config.CLEAN_DIR, config.LOG_DIR, config.REF_DIR):
        d.mkdir(parents=True, exist_ok=True)

    parsed = apply_ticker_map(parse_all())
    market_days = market_trading_days(parsed)
    log.info("%d market trading days found in raw files", len(market_days))

    universe_path = config.REF_DIR / "universe.csv"

    if universe_kwargs or not universe_path.exists():
        universe = select_universe(parsed, **universe_kwargs)
        universe.to_csv(universe_path, index=False)
    else:
        universe = pd.read_csv(universe_path, dtype={"ticker": str})
    log.info("universe: %d stocks", len(universe))

    prices = parsed[parsed["ticker"].isin(universe["ticker"])][CANON]
    actions, review = load_actions(universe["ticker"])
    if len(review):
        log.warning("%d corporate actions need manual review: %s", len(review),
                    config.LOG_DIR / "corporate_actions_review.csv")

    clean = apply_adjustments(prices, actions)
    flags = run_checks(clean, market_days, actions)
    unresolved = int((flags["resolution"] == "UNRESOLVED").sum())

    clean.to_parquet(config.CLEAN_DIR / "prices_clean.parquet", index=False)
    export_prices_csv(clean)
    info = {
        "built_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "rows": int(len(clean)), "stocks": int(clean["ticker"].nunique()),
        "first_date": str(clean["date"].min().date()),
        "last_date": str(clean["date"].max().date()),
        "market_trading_days": int(len(market_days)),
        "corporate_actions_applied": int(len(actions)),
        "flags_total": int(len(flags)), "flags_unresolved": unresolved,
        "note": "Adjusted prices are rescaled by every new split, so record this date.",
    }
    (config.CLEAN_DIR / "build_info.json").write_text(json.dumps(info, indent=2))
    print(json.dumps(info, indent=2))
    return clean


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    run()
