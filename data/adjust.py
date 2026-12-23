"""Step 5b: adjust prices and volume for splits and bonuses.

For each corporate action with factor F and ex-date X, every row of that stock
dated BEFORE X gets its price divided by F and its volume multiplied by F.
Several events simply multiply their factors together (adj_factor).

The raw columns are kept next to the adjusted ones (raw_open ... raw_volume),
so you can always show what was changed.
"""
from __future__ import annotations

import pandas as pd

PRICE_COLS = ["open", "high", "low", "close"]


def apply_adjustments(prices: pd.DataFrame, actions: pd.DataFrame) -> pd.DataFrame:
    out = prices.sort_values(["ticker", "date"]).reset_index(drop=True).copy()
    for col in PRICE_COLS + ["volume"]:
        out[f"raw_{col}"] = out[col]
    out["adj_factor"] = 1.0

    for a in actions.itertuples(index=False):
        mask = (out["ticker"] == a.ticker) & (out["date"] < a.ex_date)
        out.loc[mask, "adj_factor"] *= a.factor

    for col in PRICE_COLS:
        out[col] = (out[f"raw_{col}"] / out["adj_factor"]).round(4)
    out["volume"] = (out["raw_volume"] * out["adj_factor"]).round().astype("int64")
    return out
