"""Step 6: sanity checks. Checks FLAG problems. They never quietly fix them.

Every check returns rows with: date, ticker, check, detail.
`run_checks` collects them, attaches what you decided about each one (from
data/reference/flag_resolutions.csv) and writes data/logs/validation_flags.csv.
Anything without a written resolution shows up as UNRESOLVED, which is your to-do list.

Checks (names match the table in section 9 of the guide):
  non_positive_price / negative_volume   parse errors, placeholder rows
  ohlc_inconsistent                      low <= open,close <= high violated
  duplicate_row                          one row per date and ticker
  not_a_weekday                          weekend rows (special sessions are real; log them)
  missing_trading_days                   a stock skips market trading days
  date_not_a_market_day                  rows on a weekday the whole market did not trade (partial file?)
  move_beyond_20pct                      unadjusted split/bonus, demerger, bad tick
  row_count                              total rows near stocks x trading days
(Agreement with a second source lives in data/second_source.py.)
"""
from __future__ import annotations

import pandas as pd

from data import config

COLS = ["date", "ticker", "check", "detail"]
EPS = 1e-9


def _frame(rows) -> pd.DataFrame:
    return pd.DataFrame(rows, columns=COLS)


def check_positive(df: pd.DataFrame) -> pd.DataFrame:
    rows = []
    bad = df[(df[["open", "high", "low", "close"]] <= 0).any(axis=1)]
    rows += [(r.date, r.ticker, "non_positive_price", "a price <= 0") for r in bad.itertuples()]
    neg = df[df["volume"] < 0]
    rows += [(r.date, r.ticker, "negative_volume", f"volume={r.volume}") for r in neg.itertuples()]
    return _frame(rows)


def check_ohlc(df: pd.DataFrame) -> pd.DataFrame:
    bad = df[(df["low"] > df["open"] + EPS) | (df["low"] > df["close"] + EPS) |
             (df["high"] < df["open"] - EPS) | (df["high"] < df["close"] - EPS) |
             (df["low"] > df["high"] + EPS)]
    return _frame([(r.date, r.ticker, "ohlc_inconsistent",
                    f"O={r.open} H={r.high} L={r.low} C={r.close}") for r in bad.itertuples()])


def check_duplicates(df: pd.DataFrame) -> pd.DataFrame:
    dup = df[df.duplicated(["date", "ticker"], keep=False)]
    first = dup.drop_duplicates(["date", "ticker"])
    return _frame([(r.date, r.ticker, "duplicate_row", "more than one row for this date")
                   for r in first.itertuples()])


def check_weekdays(df: pd.DataFrame) -> pd.DataFrame:
    wk = df[df["date"].dt.day_of_week >= 5]
    return _frame([(r.date, r.ticker, "not_a_weekday",
                    f"{r.date.day_name()} row (special session or date error?)")
                   for r in wk.itertuples()])


def check_missing_days(df: pd.DataFrame, market_days: pd.DatetimeIndex) -> pd.DataFrame:
    """Gaps INSIDE a stock's life (between its first and last row). A stock that
    simply ends (delisting) or starts late (listing) is not a gap."""
    rows = []
    for ticker, g in df.groupby("ticker"):
        have = set(g["date"])
        expected = market_days[(market_days >= g["date"].min()) &
                               (market_days <= g["date"].max())]
        missing_pos = [i for i, d in enumerate(expected) if d not in have]
        run = []
        for pos in missing_pos + [None]:
            if run and (pos is None or pos != run[-1] + 1):
                a, b = expected[run[0]], expected[run[-1]]
                rows.append((a, ticker, "missing_trading_days",
                             f"{len(run)} missing market day(s) from {a.date()} to {b.date()}"))
                run = []
            if pos is not None:
                run.append(pos)
    return _frame(rows)


def check_moves(df: pd.DataFrame, actions: pd.DataFrame,
                threshold: float | None = None) -> pd.DataFrame:
    """Daily moves beyond +/-threshold on the ADJUSTED close. After a correct
    adjustment a split day should look ordinary, so anything left needs a look."""
    threshold = threshold or config.MOVE_THRESHOLD
    s = df.sort_values(["ticker", "date"]).copy()
    s["ret"] = s.groupby("ticker")["close"].pct_change()
    big = s[s["ret"].abs() > threshold]
    ex = {(a.ticker, a.ex_date): a.factor for a in actions.itertuples()}
    rows = []
    for r in big.itertuples():
        note = (f"corporate action on this date (factor {ex[(r.ticker, r.date)]:g}); "
                "still a big move after adjusting"
                if (r.ticker, r.date) in ex else "no corporate action recorded on this date")
        rows.append((r.date, r.ticker, "move_beyond_20pct", f"{r.ret:+.1%}; {note}"))
    return _frame(rows)


def check_off_calendar(df: pd.DataFrame, market_days: pd.DatetimeIndex) -> pd.DataFrame:
    """Rows on a weekday that the market did not count as a trading day. The usual cause is a
    PARTIAL download (too few rows in the whole-market file) whose rows still reached the table."""
    known = set(market_days)
    odd = df[~df["date"].isin(known) & (df["date"].dt.day_of_week < 5)]
    rows = []
    for d, g in odd.groupby("date"):
        rows.append((d, "ALL", "date_not_a_market_day",
                     f"{len(g)} row(s) on a date with too few rows market-wide to count as a trading "
                     "day: partial or bad file? (weekends are reported by not_a_weekday)"))
    return _frame(rows)


def check_row_count(df: pd.DataFrame, market_days: pd.DatetimeIndex) -> pd.DataFrame:
    in_range = market_days[(market_days >= df["date"].min()) &
                           (market_days <= df["date"].max())]
    expected = df["ticker"].nunique() * len(in_range)
    ratio = len(df) / expected if expected else 1.0
    if ratio < config.COUNT_FLAG_RATIO:
        return _frame([(pd.NaT, "ALL", "row_count",
                        f"{len(df)} rows vs ~{expected} expected "
                        f"(stocks x trading days) = {ratio:.1%}; late listings and "
                        "delistings explain part of any shortfall")])
    return _frame([])


def run_checks(df: pd.DataFrame, market_days: pd.DatetimeIndex,
               actions: pd.DataFrame, write: bool = True) -> pd.DataFrame:
    flags = pd.concat([
        check_positive(df), check_ohlc(df), check_duplicates(df), check_weekdays(df),
        check_missing_days(df, market_days), check_off_calendar(df, market_days),
        check_moves(df, actions),
        check_row_count(df, market_days),
    ], ignore_index=True)

    flags["date"] = pd.to_datetime(flags["date"])      # safe even when no flags fired
    flags["date_str"] = flags["date"].dt.strftime("%Y-%m-%d").fillna("")
    res_path = config.REF_DIR / "flag_resolutions.csv"
    if res_path.exists():
        res = pd.read_csv(res_path, comment="#", dtype=str).fillna("")
        res = res.rename(columns={"date": "date_str"})
        flags = flags.merge(res[["ticker", "date_str", "check", "resolution"]],
                            on=["ticker", "date_str", "check"], how="left")
    else:
        flags["resolution"] = None
    flags["resolution"] = flags["resolution"].fillna("UNRESOLVED")
    flags = (flags.drop(columns="date_str")
                  .sort_values(["check", "ticker", "date"]).reset_index(drop=True))

    if write:
        config.LOG_DIR.mkdir(parents=True, exist_ok=True)
        flags.to_csv(config.LOG_DIR / "validation_flags.csv", index=False)
    return flags
