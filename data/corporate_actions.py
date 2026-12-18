"""Step 5a: read NSE corporate actions and turn the free-text PURPOSE into a factor.

Download the CSV(s) by hand from NSE > Corporate Filings > Corporate Actions and put
them in data/reference/corporate_actions/ (any number of .csv files).

Factor definitions (from the guide). On the ex-date the share count goes UP and the
price drops by the same factor:
    split  from face value A to B : factor = A / B           (10 -> 2   gives 5)
    bonus  a:b (a new per b held) : factor = (a + b) / b     (1:1       gives 2)
    consolidation (reverse split) : same formula, factor < 1 (1 -> 10   gives 0.1)
Prices BEFORE the ex-date are DIVIDED by the factor, volume is MULTIPLIED.

Anything we cannot parse is NOT guessed: it goes to
data/logs/corporate_actions_review.csv. You resolve it by hand in
data/reference/manual_actions.csv (symbol,ex_date,factor,reason) with a written reason.
"""
from __future__ import annotations

import re

import pandas as pd

from data import config
from data.universe import ticker_rename_map

_CUR = r"(?:rs\.?|re\.?|inr)?\s*"
SPLIT_RE = re.compile(
    rf"from\s*{_CUR}([\d.]+)\s*/?-?\s*(?:per\s*share)?\s*to\s*{_CUR}([\d.]+)", re.I)
BONUS_RE = re.compile(r"bonus.*?(\d+)\s*:\s*(\d+)", re.I)
IGNORE_WORDS = ("dividend", "annual general meeting", "agm", "buy back", "buyback",
                "interest payment", "redemption")


def parse_purpose(text: str):
    """Return (kind, factor). kind is split / bonus / ignore / review; factor may be None."""
    t = " ".join(str(text).lower().split())
    if "bonus" in t:
        m = BONUS_RE.search(t)
        if m:
            a, b = int(m.group(1)), int(m.group(2))
            if b > 0 and a > 0:
                return "bonus", (a + b) / b
        return "review", None
    if any(w in t for w in ("split", "sub-division", "subdivision", "consolidation")):
        m = SPLIT_RE.search(t)
        if m:
            old, new = float(m.group(1)), float(m.group(2))
            if old > 0 and new > 0 and old != new:
                return "split", old / new
        return "review", None
    if any(w in t for w in IGNORE_WORDS):
        return "ignore", None
    return "review", None


def _read_raw_actions(folder) -> pd.DataFrame:
    files = sorted(folder.glob("*.csv")) if folder.exists() else []
    if not files:
        return pd.DataFrame(columns=["SYMBOL", "PURPOSE", "EX-DATE"])
    frames = []
    for f in files:
        d = pd.read_csv(f, dtype=str)
        d.columns = [c.strip().upper() for c in d.columns]
        frames.append(d[["SYMBOL", "PURPOSE", "EX-DATE"]])
    return pd.concat(frames, ignore_index=True).drop_duplicates()


def load_actions(tickers=None):
    """Return (actions, review). actions: ticker, ex_date, factor, kind, purpose."""
    raw = _read_raw_actions(config.REF_DIR / "corporate_actions")
    rename = ticker_rename_map()          # NSE may file an action under the old OR the new symbol
    rows, review = [], []
    for r in raw.itertuples(index=False):
        symbol = str(r[0]).strip().upper()
        symbol = rename.get(symbol, symbol)
        ex = pd.to_datetime(r[2], format="%d-%b-%Y", errors="coerce")
        kind, factor = parse_purpose(r[1])
        if kind == "ignore":
            continue
        if kind == "review" or pd.isna(ex):
            review.append({"ticker": symbol, "ex_date": r[2], "purpose": r[1],
                           "why": "unparsed purpose" if kind == "review" else "bad ex-date"})
            continue
        rows.append({"ticker": symbol, "ex_date": ex, "factor": factor,
                     "kind": kind, "purpose": r[1]})
    actions = pd.DataFrame(rows, columns=["ticker", "ex_date", "factor", "kind", "purpose"])

    manual_path = config.REF_DIR / "manual_actions.csv"
    if manual_path.exists():
        m = pd.read_csv(manual_path, comment="#")
        if not m.empty:
            if m["reason"].isna().any():
                raise ValueError("manual_actions.csv: every row needs a written reason")
            m = pd.DataFrame({"ticker": m["symbol"].str.strip().str.upper().replace(rename),
                              "ex_date": pd.to_datetime(m["ex_date"]),
                              "factor": m["factor"].astype(float), "kind": "manual",
                              "purpose": m["reason"]})
            actions = pd.concat([actions, m], ignore_index=True)

    actions = actions.drop_duplicates(["ticker", "ex_date", "factor"])
    if tickers is not None:
        keep = set(tickers)
        actions = actions[actions["ticker"].isin(keep)]
        review = [r for r in review if r["ticker"] in keep]
    review_df = pd.DataFrame(review, columns=["ticker", "ex_date", "purpose", "why"])
    config.LOG_DIR.mkdir(parents=True, exist_ok=True)
    review_df.to_csv(config.LOG_DIR / "corporate_actions_review.csv", index=False)
    return actions.sort_values(["ticker", "ex_date"]).reset_index(drop=True), review_df
