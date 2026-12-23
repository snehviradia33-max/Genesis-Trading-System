"""Show raw vs adjusted prices around every corporate action of one stock.
Use it for the 'adjust one split by hand' step of your validation.

    python -m data.inspect_ticker TICKER
"""
from __future__ import annotations

import sys

import pandas as pd

from data import config
from data.corporate_actions import load_actions


def main(ticker: str) -> None:
    clean = pd.read_parquet(config.CLEAN_DIR / "prices_clean.parquet")
    t = clean[clean["ticker"] == ticker.upper()].reset_index(drop=True)
    actions, _ = load_actions([ticker.upper()])
    if actions.empty:
        print("No corporate actions recorded for", ticker)
        return
    for a in actions.itertuples():
        print(f"\n=== {a.kind}: {a.purpose}  | ex-date {a.ex_date.date()} | factor {a.factor:g}")
        i = t.index[t["date"] >= a.ex_date]
        if len(i) == 0:
            continue
        lo, hi = max(i[0] - 3, 0), i[0] + 3
        view = t.loc[lo:hi, ["date", "raw_close", "adj_factor", "close"]].copy()
        view["raw_ret"] = view["raw_close"].pct_change().map("{:+.1%}".format)
        view["adj_ret"] = view["close"].pct_change().map("{:+.1%}".format)
        print(view.to_string(index=False))


if __name__ == "__main__":
    main(sys.argv[1])
