"""Steps 13 + 14 in one command: collect the evidence your validator will ask for.

    python -m data.validate_week1                 # second source + split checks
    python -m data.validate_week1 --skip-yahoo    # offline: only the split checks
    python -m data.validate_week1 --n-splits 5 --yahoo-n 30

Step 14, "adjust one split by hand", is done here in two independent ways:
  (a) RECOMPUTE: multiply the factors of all later corporate actions yourself and
      compare with the adj_factor stored in the table;
  (b) SANITY: the raw price should drop by roughly the factor on the ex-date
      (raw_before / raw_on_ex_date ~ factor), and the ADJUSTED return that day
      should look like an ordinary day.
The printed table shows the raw numbers so you can also redo one by calculator.
A script PASS is evidence, not a sign-off: the validator still signs VALIDATION.md.

Output: data/logs/validation_summary.md (paste its numbers into VALIDATION.md).
"""
from __future__ import annotations

import argparse
from datetime import datetime

import pandas as pd

from data import config
from data.corporate_actions import load_actions


def hand_check(clean: pd.DataFrame, actions: pd.DataFrame, ticker: str,
               ex_date: pd.Timestamp, factor: float,
               move_tol: float = 0.10, ratio_tol: float = 0.15) -> dict:
    """Check one corporate action. Returns a dict with the numbers and a verdict."""
    t = clean[clean["ticker"] == ticker].sort_values("date").reset_index(drop=True)
    idx = t.index[t["date"] >= ex_date]
    if len(idx) == 0 or idx[0] == 0:
        return {"ticker": ticker, "ex_date": ex_date.date(), "factor": factor,
                "verdict": "SKIP (ex-date outside this stock's data)"}
    i = idx[0]

    # (a) recompute the adj_factor of the day BEFORE the ex-date from scratch
    later = actions[(actions["ticker"] == ticker) & (actions["ex_date"] > t["date"][i - 1])]
    expected_factor = float(later["factor"].prod()) if len(later) else 1.0
    stored_factor = float(t["adj_factor"][i - 1])

    # (b) price behaviour around the ex-date
    raw_before, raw_on = float(t["raw_close"][i - 1]), float(t["raw_close"][i])
    implied = raw_before / raw_on
    adj_ret = float(t["close"][i] / t["close"][i - 1] - 1)
    factor_ok = abs(stored_factor / expected_factor - 1) < 1e-9
    ratio_ok = abs(implied / factor - 1) <= ratio_tol
    move_ok = abs(adj_ret) <= move_tol
    verdict = "PASS" if (factor_ok and ratio_ok and move_ok) else "CHECK"
    why = []
    if not factor_ok:
        why.append("stored adj_factor != recomputed")
    if not ratio_ok:
        why.append(f"raw drop {implied:.2f}x vs factor {factor:g}")
    if not move_ok:
        why.append(f"adjusted ex-date move {adj_ret:+.1%}")
    return {"ticker": ticker, "ex_date": ex_date.date(), "factor": factor,
            "raw_before": raw_before, "raw_on_ex": raw_on, "implied_drop": round(implied, 3),
            "adj_factor_stored": stored_factor, "adj_factor_recomputed": expected_factor,
            "adj_return_on_ex": round(adj_ret, 4),
            "verdict": verdict + (f" ({'; '.join(why)})" if why else "")}


def run_split_checks(clean: pd.DataFrame, n: int = 3) -> pd.DataFrame:
    actions, _ = load_actions(clean["ticker"].unique())
    if actions.empty:
        print("No corporate actions found for the universe. Put NSE CSVs in "
              "data/reference/corporate_actions/ and run python -m data.build first.")
        return pd.DataFrame()
    in_range = actions[(actions["ex_date"] > clean["date"].min()) &
                       (actions["ex_date"] <= clean["date"].max())]
    # spread the checks over different stocks, biggest factors first (most informative)
    picks = (in_range.assign(size=(in_range["factor"].map(lambda f: max(f, 1 / f))))
                     .sort_values("size", ascending=False)
                     .drop_duplicates("ticker").head(n))
    rows = [hand_check(clean, actions, p.ticker, p.ex_date, p.factor)
            for p in picks.itertuples()]
    res = pd.DataFrame(rows)
    for r in rows:
        print(f"\n--- {r['ticker']}  ex-date {r['ex_date']}  factor {r['factor']:g}  -> {r['verdict']}")
        if "raw_before" in r:
            print(f"    raw close before: {r['raw_before']}   on ex-date: {r['raw_on_ex']}   "
                  f"raw drop: {r['implied_drop']}x")
            print(f"    adj_factor stored {r['adj_factor_stored']:g}  recomputed "
                  f"{r['adj_factor_recomputed']:g}   adjusted ex-date return {r['adj_return_on_ex']:+.2%}")
    return res


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--n-splits", type=int, default=3)
    ap.add_argument("--yahoo-n", type=int, default=20)
    ap.add_argument("--skip-yahoo", action="store_true")
    a = ap.parse_args()

    clean = pd.read_parquet(config.CLEAN_DIR / "prices_clean.parquet")
    lines = [f"# Validation summary  ({datetime.now():%Y-%m-%d %H:%M})", ""]

    # ---- step 14
    print("=== Step 14: split / bonus cross-check ===")
    splits = run_split_checks(clean, a.n_splits)
    lines += ["## Split / bonus checks (step 14)"]
    if splits.empty:
        lines += ["No corporate actions available to check."]
    else:
        passed = int(splits["verdict"].str.startswith("PASS").sum())
        lines += [f"{passed}/{len(splits)} passed", "",
                  splits[["ticker", "ex_date", "factor", "implied_drop", "adj_factor_stored",
                          "adj_return_on_ex", "verdict"]].to_markdown(index=False)
                  if hasattr(splits, "to_markdown") and _has_tabulate()
                  else splits.to_string(index=False)]

    # ---- step 13
    lines += ["", "## Second source (step 13)"]
    if a.skip_yahoo:
        lines += ["Skipped (--skip-yahoo)."]
    else:
        print("\n=== Step 13: second source (Yahoo Finance) ===")
        try:
            from data.second_source import compare
            rep = compare(clean, n=a.yahoo_n)
            config.LOG_DIR.mkdir(parents=True, exist_ok=True)
            rep.to_csv(config.LOG_DIR / "second_source_report.csv", index=False)
            counts = rep["result"].value_counts().to_dict()
            print(rep.to_string(index=False))
            print("\nresults:", counts)
            lines += [f"{len(rep)} random rows compared: {counts}",
                      "Mismatches need a look: see data/logs/second_source_report.csv"]
        except ImportError:
            print("yfinance is not installed: run  pip install yfinance")
            lines += ["yfinance not installed, not run."]

    # ---- flags
    fpath = config.LOG_DIR / "validation_flags.csv"
    if fpath.exists():
        flags = pd.read_csv(fpath)
        unresolved = int((flags["resolution"] == "UNRESOLVED").sum())
        lines += ["", "## Flags", f"{len(flags)} total, {unresolved} unresolved"]
        print(f"\nFlags: {len(flags)} total, {unresolved} unresolved")

    out = config.LOG_DIR / "validation_summary.md"
    out.write_text("\n".join(lines) + "\n")
    print(f"\nSummary written to {out}")


def _has_tabulate() -> bool:
    try:
        import tabulate  # noqa: F401
        return True
    except ImportError:
        return False


if __name__ == "__main__":
    main()
