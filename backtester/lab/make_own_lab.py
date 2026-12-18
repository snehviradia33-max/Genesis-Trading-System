"""Section 8, steps 1-3: build your OWN five-day lab folder from your Week 0 data.

    python make_own_lab.py --ticker RELIANCE
    python make_own_lab.py --ticker RELIANCE --start 2025-03-10 --shares 10 --buy-day 2 --sell-day 4

What it does:
  1. Reads your clean table READ-ONLY (data/clean/prices_clean.parquet, else prices.csv).
     Your raw and clean files are never modified.
  2. Finds five trading days in a row for that stock where:
       * every day exists for the stock, and they are consecutive MARKET trading days
       * no split or bonus has its ex-date inside the five days
  3. Writes backtester/lab_own/lab_prices.csv  (date,open,close; plain numbers, ISO dates,
     oldest first). It uses the RAW prices (what really traded), not the adjusted ones.
  4. Chooses your rule (buy day, sell day, shares) and a starting cash that comfortably
     pays for the buy plus the fee, and writes rule.json.
  5. Copies run.py, run.cpp and the README / VALIDATION templates into the new folder,
     and runs run.py once to save actual.txt.

The practice folder (backtester/lab) is left exactly as it is, as the guide asks.
"""
from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))


def load_table(clean_dir: Path) -> pd.DataFrame:
    pq, csv = clean_dir / "prices_clean.parquet", clean_dir / "prices.csv"
    if pq.exists():
        df = pd.read_parquet(pq)
        if {"raw_open", "raw_close"} <= set(df.columns):
            return df.assign(use_open=df["raw_open"], use_close=df["raw_close"])
    if csv.exists():
        print("NOTE: raw columns not found, using prices.csv (split-adjusted). Fine only if "
              "your five days are recent; check the prices against NSE.")
        df = pd.read_csv(csv, parse_dates=["date"])
        return df.assign(use_open=df["open"], use_close=df["close"])
    raise SystemExit(f"No clean table in {clean_dir}. Run python -m data.build first.")


def find_window(df: pd.DataFrame, ticker: str, actions: pd.DataFrame, start=None, n=5):
    all_days = sorted(df["date"].unique())
    have = set(df.loc[df["ticker"] == ticker, "date"])
    ex_dates = set(actions.loc[actions["ticker"] == ticker, "ex_date"]) if len(actions) else set()
    if start is not None:
        starts = [i for i, d in enumerate(all_days) if d == pd.Timestamp(start)]
        if not starts:
            raise SystemExit(f"{start} is not a trading day in your data.")
        order = starts
    else:   # start from the middle of the data and search outward, so we avoid the edges
        mid = len(all_days) // 2
        order = sorted(range(len(all_days) - n + 1), key=lambda i: abs(i - mid))
    for i in order:
        window = all_days[i:i + n]
        if len(window) < n or not all(d in have for d in window):
            continue
        if any(window[0] < e <= window[-1] for e in ex_dates):
            continue
        return window
    raise SystemExit(f"No clean five-day window found for {ticker}. Try another ticker or --start.")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--ticker", required=True)
    ap.add_argument("--start", help="first of the five days, YYYY-MM-DD (default: auto)")
    ap.add_argument("--shares", type=int, default=10)
    ap.add_argument("--buy-day", type=int, default=2)
    ap.add_argument("--sell-day", type=int, default=4)
    ap.add_argument("--clean-dir", type=Path, default=ROOT / "data" / "clean")
    ap.add_argument("--out", type=Path, default=ROOT / "backtester" / "lab_own")
    a = ap.parse_args()
    if not (1 <= a.buy_day < a.sell_day <= 5):
        raise SystemExit("Need 1 <= buy-day < sell-day <= 5")
    ticker = a.ticker.upper()

    df = load_table(a.clean_dir)
    if ticker not in set(df["ticker"]):
        raise SystemExit(f"{ticker} is not in your universe. Pick one from data/reference/universe.csv")
    try:
        from data.corporate_actions import load_actions
        actions, _ = load_actions([ticker])
    except Exception as exc:   # no corporate-action files yet
        print("NOTE: could not read corporate actions:", exc)
        actions = pd.DataFrame(columns=["ticker", "ex_date"])

    window = find_window(df, ticker, actions, a.start)
    rows = (df[(df["ticker"] == ticker) & (df["date"].isin(window))]
            .sort_values("date")[["date", "use_open", "use_close"]])
    rows = rows.assign(date=rows["date"].dt.strftime("%Y-%m-%d"),
                       use_open=rows["use_open"].round(2), use_close=rows["use_close"].round(2))

    a.out.mkdir(parents=True, exist_ok=True)
    csv_path = a.out / "lab_prices.csv"
    with open(csv_path, "w", newline="") as f:
        f.write("date,open,close\n")
        for r in rows.itertuples(index=False):
            f.write(f"{r.date},{r.use_open:.2f},{r.use_close:.2f}\n")   # no rupee sign, no commas

    buy_open = float(rows["use_open"].iloc[a.buy_day - 1])
    need = a.shares * buy_open * 1.001
    cash = math.ceil(need * 1.2 / 1000) * 1000          # at least 20% headroom, round number
    rule = {"ticker": ticker, "days": list(rows["date"]), "cash": cash, "shares": a.shares,
            "buy_day": a.buy_day, "sell_day": a.sell_day, "fee": 0.001,
            "source": "RAW prices from data/clean/prices_clean.parquet (raw_open, raw_close)"}
    (a.out / "rule.json").write_text(json.dumps(rule, indent=2))

    for name in ("run.py", "run.cpp", "README.md", "VALIDATION.md"):
        shutil.copy(HERE / name, a.out / name)
    cmd = (f"python run.py --prices lab_prices.csv --cash {cash} --buy-day {a.buy_day} "
           f"--sell-day {a.sell_day} --shares {a.shares}")
    r = subprocess.run([sys.executable] + cmd.split()[1:], cwd=a.out, capture_output=True, text=True)
    (a.out / "actual.txt").write_text(r.stdout)
    print(f"Wrote {a.out}")
    print(rows.to_string(index=False))
    print(f"\nRule: buy {a.shares} on day {a.buy_day}, sell on day {a.sell_day}, start cash {cash}")
    try:
        shown = a.out.relative_to(ROOT)
    except ValueError:      # --out outside the repo
        shown = a.out
    print(f"Run : cd {shown} && {cmd} > actual.txt")
    print("Then: python ../lab/own_report.py --dir .   (final-equity check + your three lines)")
    if r.returncode:
        print("run.py stopped:", r.stderr.strip())


if __name__ == "__main__":
    main()
