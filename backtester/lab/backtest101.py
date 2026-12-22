
from __future__ import annotations

import csv
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
FEE_RATE = 0.001


def load(path=None):
    path = path or HERE / "lab_prices.csv"
    with open(path, encoding="utf-8-sig", newline="") as f:
        return [(r["date"], float(r["open"]), float(r["close"])) for r in csv.DictReader(f)]


# the engine
def simulate(prices, rule, cash=1000.0, fee_rate=FEE_RATE):
    cash, shares = float(cash), 0
    closes, rows, skipped, fees = [], [], [], 0.0
    for day, (date, opening, close) in enumerate(prices, start=1):
        target = rule(day, list(closes))             
        order = target - shares
        fee = abs(order) * opening * fee_rate
        new_cash = cash - order * opening - fee
        if order != 0 and new_cash < 0:
            skipped.append((date, order, f"need {order * opening + fee:.2f}, have {cash:.2f}"))
            order, fee, new_cash = 0, 0.0, cash   
        cash, shares, fees = new_cash, shares + order, fees + fee
        equity = cash + shares * close
        rows.append({"date": date, "open": opening, "close": close, "order": order,"shares": shares, "fee": fee, "cash": cash, "equity": equity})
        closes.append(close)                        
    return {"rows": rows, "skipped": skipped, "fees": fees}


# the rules
def rule_a(day, past_closes):
    return 5 if 2 <= day < 5 else 0


def rule_b(day, past_closes, window=3, qty=5):
    if len(past_closes) < window:
        return 0
    return qty if past_closes[-1] > sum(past_closes[-window:]) / window else 0


# the numbers
def equity_curve(result):
    return [r["equity"] for r in result["rows"]]


def total_return(result, start_equity=1000.0):
    return equity_curve(result)[-1] / start_equity - 1


def max_drawdown(equities):
    peak, worst = equities[0], 0.0
    for e in equities:
        peak = max(peak, e)
        worst = max(worst, (peak - e) / peak)
    return worst


def daily_account_returns(equities):
    return [None] + [equities[i] / equities[i - 1] - 1 for i in range(1, len(equities))]


def buy_and_hold(prices, qty=5, cash=1000.0, fee_rate=FEE_RATE):
    b, s = prices[0][1], prices[-1][1]
    return cash + qty * (s - b) - fee_rate * qty * (b + s)


def sharpe_like(equities):
    r = [x for x in daily_account_returns(equities) if x is not None]
    if len(r) < 2:
        return float("nan")
    m = sum(r) / len(r)
    sd = math.sqrt(sum((x - m) ** 2 for x in r) / (len(r) - 1))
    return m / sd if sd else float("nan")


def summary(name, result, prices):
    eq = equity_curve(result)
    return (f"{name:<8} final {eq[-1]:>9.2f}   return {100 * total_return(result):>6.2f}%   "
            f"max drawdown {100 * max_drawdown(eq):>5.2f}%   fees {result['fees']:.2f}   "
            f"trades skipped {len(result['skipped'])}")


def main():
    prices = load()
    a, b = simulate(prices, rule_a), simulate(prices, rule_b)
    print(summary("Rule A", a, prices))
    print(summary("Rule B", b, prices))
    bh = buy_and_hold(prices)
    print(f"{'Hold':<8} final {bh:>9.2f}   (buy 5 at first open, sell at last open)")
    print("Cash     final   1000.00   (do nothing)")


if __name__ == "__main__":
    main()
