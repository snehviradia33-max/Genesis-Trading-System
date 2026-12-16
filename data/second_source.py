"""Check our adjusted closes against Yahoo Finance (a SECOND, independent source).

    pip install yfinance
    python -m data.second_source

Compare like with like: our close is split/bonus-adjusted but NOT dividend-adjusted,
so we compare with Yahoo's plain 'Close' (auto_adjust=False), not 'Adj Close'.
Yahoo is unofficial and sometimes wrong, so a mismatch means 'look into it', not
'we are wrong'. Needs internet; the result goes to data/logs/second_source_report.csv.
"""
from __future__ import annotations

import pandas as pd

from data import config


def fetch_yahoo_close(ticker: str, start, end) -> pd.Series:
    import yfinance as yf   # imported here so the rest of the pipeline needs no yfinance
    df = yf.download(f"{ticker}.NS", start=str(start), end=str(end), auto_adjust=False,
                     progress=False)
    if isinstance(df.columns, pd.MultiIndex):      # newer yfinance returns 2-level columns
        df.columns = df.columns.get_level_values(0)
    s = df["Close"].copy()
    s.index = pd.to_datetime(s.index).tz_localize(None).normalize()
    return s


def compare(clean: pd.DataFrame, n: int = 20, seed: int = 7, tol: float = 0.01,
            fetch=fetch_yahoo_close) -> pd.DataFrame:
    sample = clean.sample(n=min(n, len(clean)), random_state=seed)
    rows = []
    for ticker, g in sample.groupby("ticker"):
        lo, hi = g["date"].min(), g["date"].max() + pd.Timedelta(days=1)
        try:
            ys = fetch(ticker, lo.date(), hi.date())
        except Exception as exc:            # network errors, delisted tickers ...
            rows += [(r.date.date(), ticker, r.close, None, None, f"fetch failed: {exc}")
                     for r in g.itertuples()]
            continue
        for r in g.itertuples():
            y = ys.get(r.date)
            if y is None or pd.isna(y):
                rows.append((r.date.date(), ticker, r.close, None, None, "no Yahoo bar"))
            else:
                diff = r.close / float(y) - 1
                rows.append((r.date.date(), ticker, r.close, float(y), diff,
                             "OK" if abs(diff) <= tol else "MISMATCH"))
    rep = pd.DataFrame(rows, columns=["date", "ticker", "our_close", "yahoo_close",
                                      "rel_diff", "result"])
    return rep


def main() -> None:
    clean = pd.read_parquet(config.CLEAN_DIR / "prices_clean.parquet")
    rep = compare(clean)
    config.LOG_DIR.mkdir(parents=True, exist_ok=True)
    rep.to_csv(config.LOG_DIR / "second_source_report.csv", index=False)
    print(rep.to_string(index=False))
    print("\nresults:", rep["result"].value_counts().to_dict())


if __name__ == "__main__":
    main()
