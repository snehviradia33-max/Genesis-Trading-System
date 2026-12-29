# Daily replay for many stocks. Run from the W2Guide01 folder:
#   python reference/replay.py prices.csv weights.csv 0.001 0
# The last two numbers are the fee rate and the slippage rate.
import csv
import math
import sys


def fail(message):
    sys.exit("Error: " + message)


if len(sys.argv) not in (3, 5):
    fail("usage: replay.py prices.csv weights.csv [fee slippage]")
price_file, weight_file = sys.argv[1], sys.argv[2]
fee, slip = (float(sys.argv[3]), float(sys.argv[4])) if len(sys.argv) == 5 else (0.001, 0.0)
if not (0 <= fee < 1 and 0 <= slip < 1):
    fail("fee and slippage must be between 0 and 1")


def load(path):
    """Read a CSV into {date: {ticker: row}}, refusing duplicate rows."""
    days = {}
    with open(path, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            group = days.setdefault(row["date"], {})
            if row["ticker"] in group:
                fail(f"duplicate row in {path}: {row['date']} {row['ticker']}")
            group[row["ticker"]] = row
    return days


prices, weights = load(price_file), load(weight_file)
if not prices:
    fail(f"no rows in {price_file}")
for day in weights:
    if day not in prices:
        fail(f"weights.csv has a date with no prices: {day}")

names = sorted(prices[min(prices)])
cash = 1000.0
held = dict.fromkeys(names, 0)
pending = {}   # target shares decided last night, filled at today's open

for day in sorted(prices):
    rows = prices[day]
    if sorted(rows) != names:
        fail(f"{day} should have exactly one price row for each of {', '.join(names)}")
    for name, row in rows.items():
        if not all(0 < float(row[k]) < math.inf for k in ("open", "close")):
            fail(f"bad price on {day} for {name}")

    # Sells first so their cash can pay for the buys. Tickers in A-Z order.
    for sign in (-1, 1):
        for name in names:
            if name not in pending:
                continue
            q = pending[name] - held[name]
            if sign * q <= 0:
                continue
            fill = float(rows[name]["open"]) * (1 + sign * slip)
            if sign > 0:
                # Buy only what the cash can pay for, fee included.
                q = min(q, math.floor(cash / (fill * (1 + fee)) + 1e-10))
            if q == 0:
                continue
            cost = abs(q) * fill * fee
            cash -= q * fill + cost
            held[name] += q
            print(f"FILL {day} {name} {q} {fill:.4f} {cost:.4f}")

    equity = cash + sum(held[k] * float(rows[k]["close"]) for k in names)
    print(f"DAY {day} {cash:.4f} {equity:.4f}")

    pending = {}
    if day in weights:
        if sorted(weights[day]) != names:
            fail(f"weights on {day} must list every ticker exactly once")
        targets = {k: float(weights[day][k]["target_weight"]) for k in names}
        if min(targets.values()) < 0:
            fail(f"negative weight on {day}")
        if sum(targets.values()) > 1 + 1e-10:
            fail(f"weights on {day} add up to more than 1")
        for k in names:
            # All targets use the same equity, valued at today's close.
            pending[k] = math.floor(equity * targets[k] / float(rows[k]["close"]) + 1e-10)
