"""Week 1 lab: the smallest possible backtester.

A loop that walks through five days of prices and keeps three numbers:
cash, shares and equity (= cash + shares x close).

Default rule (Rule A): start 1000 cash, buy 5 shares at the open of day 2,
sell all 5 at the open of day 5, fee 0.1% of the money traded on every trade.

    python run.py                                  # the practice rule
    python run.py > actual.txt                     # then compare with expected.txt
    python run.py --prices my_prices.csv --cash 5000 --buy-day 2 --sell-day 4 --shares 10

Output columns: date trade shares fee cash equity simple% log%
"""
import argparse
import csv
import math
import sys

N_DAYS = 5   # the lab is exactly five days


def load_prices(path):
    """Read and VALIDATE the whole file before anything is printed."""
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    if len(rows) != N_DAYS:
        raise ValueError(f"Expected exactly {N_DAYS} days but found {len(rows)} in {path}")
    dates = [r["date"] for r in rows]
    if len(set(dates)) != len(dates):
        raise ValueError("Dates must all be different (a date appears more than once)")
    if dates != sorted(dates):       # ISO dates sort correctly as text
        raise ValueError("Dates must be oldest first")
    out = []
    for r in rows:
        try:
            opening, close = float(r["open"]), float(r["close"])
        except ValueError:
            raise ValueError(f"Bad price on {r['date']}: not a number") from None
        if not all(math.isfinite(x) and x > 0 for x in (opening, close)):
            raise ValueError(f"Bad price on {r['date']}")
        out.append((r["date"], opening, close))
    return out


def check_rule(cash, buy_day, sell_day, shares_to_trade, fee_rate):
    """Refuse rules the lab does not allow (Rule A: no borrowing, no selling what you do not own)."""
    if not (1 <= buy_day < sell_day <= N_DAYS):
        raise ValueError(f"Need 1 <= buy-day < sell-day <= {N_DAYS} (you cannot sell before you buy)")
    if shares_to_trade <= 0:
        raise ValueError("shares must be greater than 0 (selling shares you do not own is not allowed)")
    if cash <= 0:
        raise ValueError("cash must be greater than 0")
    if not (0 <= fee_rate < 1):
        raise ValueError("fee must be between 0 and 1 (0.001 means 0.1%)")


def run(prices, cash=1000.0, buy_day=2, sell_day=5, shares_to_trade=5, fee_rate=0.001):
    """Return one dict per day. The plan (which days to trade) is fixed before day 1."""
    check_rule(cash, buy_day, sell_day, shares_to_trade, fee_rate)
    cash, shares = float(cash), 0          # set ONCE, before the loop
    previous_close = None
    rows = []
    for day, (date, opening, close) in enumerate(prices, start=1):
        trade = 0                          # reset every day
        if day == buy_day:
            trade = shares_to_trade        # positive = buy
        if day == sell_day:
            trade = -shares                # negative = sell everything we hold
        fee = abs(trade) * opening * fee_rate      # abs() keeps the fee positive on sells
        new_cash = cash - trade * opening - fee
        if new_cash < -1e-9:
            raise ValueError(f"Not enough cash on {date}: need {trade * opening + fee:.2f}, "
                             f"have {cash:.2f}")
        cash = new_cash
        shares += trade
        equity = cash + shares * close
        if previous_close is None:
            simple = log_ret = None        # day 1 has no yesterday: NA, not 0
        else:
            ratio = close / previous_close          # work out today's return FIRST ...
            simple, log_ret = 100 * (ratio - 1), 100 * math.log(ratio)
        previous_close = close                      # ... THEN save today's close for tomorrow
        rows.append({"date": date, "trade": trade, "shares": shares, "fee": fee,
                     "cash": cash, "equity": equity, "simple": simple, "log": log_ret})
    return rows


def format_row(r):
    returns = "NA NA" if r["simple"] is None else f"{r['simple']:.2f} {r['log']:.2f}"
    return (f"{r['date']} {r['trade']} {r['shares']} {r['fee']:.2f} "
            f"{r['cash']:.2f} {r['equity']:.2f} {returns}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--prices", default="lab_prices.csv")
    ap.add_argument("--cash", type=float, default=1000.0)
    ap.add_argument("--buy-day", type=int, default=2)
    ap.add_argument("--sell-day", type=int, default=5)
    ap.add_argument("--shares", type=int, default=5)
    ap.add_argument("--fee", type=float, default=0.001, help="fee rate, 0.001 = 0.1%%")
    a = ap.parse_args(argv)
    try:
        prices = load_prices(a.prices)
        rows = run(prices, a.cash, a.buy_day, a.sell_day, a.shares, a.fee)
    except (ValueError, OSError) as exc:
        print(exc, file=sys.stderr)
        return 1
    for r in rows:
        print(format_row(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
