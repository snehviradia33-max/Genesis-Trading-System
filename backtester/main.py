import argparse
import csv
from bisect import bisect_right
from collections import defaultdict
import math


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def backtest(prices, weights, cash, cost):
    opens = defaultdict(dict)
    closes = defaultdict(dict)
    for r in read_csv(prices):
        d, t = r["date"], r["ticker"]
        o, c = float(r["open"]), float(r["close"])
        if not all(math.isfinite(x) and x > 0 for x in (o, c)):
            raise ValueError(f"Invalid price: {d} {t}")
        opens[d][t], closes[d][t] = o, c
    dates = sorted(opens)
    targets = defaultdict(dict)
    for r in read_csv(weights):
        w = float(r["weight"])
        if not math.isfinite(w) or w < 0:
            raise ValueError("Weights must be nonnegative")
        targets[r["date"]][r["ticker"]] = w
    scheduled = {}
    for d in sorted(targets):
        if sum(targets[d].values()) > 1 + 1e-9:
            raise ValueError(f"Weights exceed 1 on {d}")
        i = bisect_right(dates, d)
        if i < len(dates):
            scheduled[dates[i]] = targets[d]
    shares = {}
    last_close = {}
    result = []
    for d in dates:
        op = opens[d]
        if d in scheduled:
            target = scheduled[d]
            value = cash + sum(n * op[t] for t, n in shares.items() if t in op)
            for t in sorted(set(shares) | set(target)):
                if t not in op:
                    continue
                old = shares.get(t, 0.0)
                new = target.get(t, 0.0) * value / op[t]
                trade = new - old
                cash -= trade * op[t] + cost * abs(trade * op[t])
                if new == 0:
                    shares.pop(t, None)
                else:
                    shares[t] = new
        last_close.update(closes[d])
        equity = cash + sum(n * last_close[t] for t, n in shares.items())
        result.append((d, equity))
    return result


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--prices", required=True)
    p.add_argument("--weights", required=True)
    p.add_argument("--cash", type=float, required=True)
    p.add_argument("--cost", type=float, required=True)
    p.add_argument("--out", required=True)
    a = p.parse_args()
    rows = backtest(a.prices, a.weights, a.cash, a.cost)
    with open(a.out, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["date", "equity"])
        writer.writerows(rows)


if __name__ == "__main__":
    main()
