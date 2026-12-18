"""Section 8, steps 5 and the 'three lines' you hand in, worked out for you.

    cd backtester/lab_own
    python run.py --prices lab_prices.csv --cash 5000 --buy-day 2 --sell-day 4 --shares 10 > actual.txt
    python ../lab/own_report.py --dir .

Reads rule.json, lab_prices.csv and actual.txt from --dir and prints:

  1. THE FINAL-EQUITY CHECK (the validator does this on a calculator):
         final equity = C + n * (S - B) - 0.001 * n * (B + S)
     compared with the last line of actual.txt, to the paisa. Only valid for the
     'buy at the open, sell at the open, start with cash' rule.
  2. THE THREE LINES for your README, with dates and numbers:
       - the stock's biggest daily move
       - the account's biggest daily change, and why (split into its parts)
       - what the fees cost you in total
Everything is recomputed from the two files; nothing is taken from run.py's internals.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path


def read_text_any(path):
    """PowerShell's `>` writes UTF-16 (with a BOM) in older versions; Linux/macOS write UTF-8."""
    data = Path(path).read_bytes()
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return data.decode("utf-16")
    return data.decode("utf-8-sig")


def read_actual(path):
    rows = []
    for line in read_text_any(path).strip().splitlines():
        p = line.split()
        rows.append({"date": p[0], "trade": int(p[1]), "shares": int(p[2]), "fee": float(p[3]),
                     "cash": float(p[4]), "equity": float(p[5])})
    return rows


def read_prices(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return [(r["date"], float(r["open"]), float(r["close"])) for r in csv.DictReader(f)]


def final_equity_formula(cash, n, buy_open, sell_open, fee):
    return cash + n * (sell_open - buy_open) - fee * n * (buy_open + sell_open)


def report(dirpath):
    d = Path(dirpath)
    rule = json.loads((d / "rule.json").read_text())
    prices = read_prices(d / "lab_prices.csv")
    actual = read_actual(d / "actual.txt")
    if len(actual) != len(prices):
        raise SystemExit("actual.txt does not have one line per day. Run the program first.")
    out = []

    # ---- 1. final equity check
    n, bd, sd = rule["shares"], rule["buy_day"], rule["sell_day"]
    B, S = prices[bd - 1][1], prices[sd - 1][1]
    want = final_equity_formula(rule["cash"], n, B, S, rule["fee"])
    got = actual[-1]["equity"]
    ok = abs(want - got) < 0.005
    held_at_end = actual[-1]["shares"]
    out.append("FINAL EQUITY CHECK")
    out.append(f"  C={rule['cash']:.2f}  n={n}  B={B:.2f} (day {bd} open)  S={S:.2f} (day {sd} open)")
    out.append(f"  formula: {rule['cash']:.2f} + {n}*({S:.2f}-{B:.2f}) - {rule['fee']}*{n}*({B:.2f}+{S:.2f})"
               f" = {want:.2f}")
    out.append(f"  last line of actual.txt: {got:.2f}   ->  {'MATCH to the paisa' if ok else 'MISMATCH'}")
    if held_at_end:
        out.append("  NOTE: you still hold shares on the last day, so this formula does not apply.")
    if not ok:
        out.append("  >>> investigate before handing in")

    # ---- 2. the three lines
    stock_moves = [(prices[i][0], prices[i][2] / prices[i - 1][2] - 1, prices[i - 1][2], prices[i][2])
                   for i in range(1, len(prices))]
    sm = max(stock_moves, key=lambda x: abs(x[1]))
    out.append("\nTHREE LINES FOR YOUR README")
    out.append(f"  1. Biggest stock move: {sm[1]:+.2%} on {sm[0]} (close {sm[2]:.2f} -> {sm[3]:.2f}).")

    acct = []
    for i in range(1, len(actual)):
        prev, cur = actual[i - 1], actual[i]
        change = cur["equity"] - prev["equity"]
        overnight = prev["shares"] * (prices[i][2] - prices[i - 1][2])        # shares held from yesterday
        at_open = cur["trade"] * (prices[i][2] - prices[i][1])                # traded today, valued at close
        acct.append((cur["date"], change / prev["equity"], change, prev["shares"], overnight,
                     cur["trade"], at_open, cur["fee"]))
    am = max(acct, key=lambda x: abs(x[1]))
    date, pct, chg, held, over, trd, at_open, fee = am
    parts = []
    if held:
        parts.append(f"{held} shares held overnight moved {over:+.2f}")
    if trd:
        parts.append(f"the {'buy' if trd > 0 else 'sale'} of {abs(trd)} at the open was worth "
                     f"{at_open:+.2f} by the close")
    if fee:
        parts.append(f"fee -{fee:.2f}")
    out.append(f"  2. Biggest account change: {pct:+.2%} ({chg:+.2f}) on {date}: " +
               ("; ".join(parts) if parts else "no position and no trade") + ".")
    # The parts add up exactly in theory, but actual.txt holds numbers rounded to 2 decimals,
    # so allow a little rounding noise and only complain about a real gap.
    gap = (over + at_open - fee) - chg
    if abs(gap) > 0.02:
        out.append(f"  (warning: the parts differ from the total by {gap:+.2f}; check actual.txt)")

    total_fees = sum(r["fee"] for r in actual)
    price_gain = want + total_fees - rule["cash"] if ok and not held_at_end else None
    extra = (f" (the price gain before fees was {price_gain:+.2f}, so fees took "
             f"{total_fees / abs(price_gain):.0%} of it)" if price_gain else "")
    out.append(f"  3. Total fees: {total_fees:.2f}{extra}.")
    text = "\n".join(out)
    print(text)
    return ok, text


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dir", default=".")
    args = ap.parse_args()
    ok, _ = report(args.dir)
    sys.exit(0 if ok else 1)
