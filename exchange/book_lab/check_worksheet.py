"""Check YOUR hand-worked worksheet.csv against the engine, line by line.

    python check_worksheet.py                    # reads worksheet.csv and orders.txt here
    python check_worksheet.py my_sheet.csv

Fill in three columns for each input line (the guide's section 4):
    bids_after       the buy side after that line, best first, like  D:6   or  D:6, G:2
    asks_after       the sell side after that line, best first, like  B:3, C:5, A:4
    traded_so_far    total shares traded so far (a number)
Write - (or leave blank) for an empty side. 'B:3' means order B has 3 shares waiting.
The what_happened column is for your own words and is not checked.

It reports the FIRST line where your book differs from the engine, which is exactly the
guide's advice for when you and your teammate disagree. It does not show the answers for
lines you have not filled in, so work first, then check.
"""
from __future__ import annotations

import argparse
import csv
import re
import sys
from pathlib import Path

from book import Book, parse_orders

HERE = Path(__file__).resolve().parent
EMPTY = {"", "-", "\u2014", "\u2013", "none"}


def parse_side(text):
    """'B:3, C:5, A:4' -> [('B', 3), ('C', 5), ('A', 4)].  Empty -> []."""
    text = (text or "").strip()
    if text.lower() in EMPTY:
        return []
    pairs = []
    for piece in re.split(r"[,;]\s*|\s+", text):
        if not piece:
            continue
        m = re.fullmatch(r"([A-Za-z0-9_]+):(\d+)", piece)
        if not m:
            raise ValueError(f"cannot read '{piece}' (write it like B:3)")
        pairs.append((m.group(1), int(m.group(2))))
    return pairs


def expected_states(orders_path):
    rows = parse_orders(Path(orders_path).read_text(encoding="utf-8-sig").splitlines())
    book, states = Book(), []
    for row in rows:
        book.process(row)
        states.append((book.ladder("B"), book.ladder("S"), book.traded))
    return rows, states


def check(sheet_path, orders_path):
    rows, states = expected_states(orders_path)
    with open(sheet_path, encoding="utf-8-sig", newline="") as f:
        sheet = list(csv.DictReader(f))
    if len(sheet) != len(rows):
        return [f"the sheet has {len(sheet)} rows but orders.txt has {len(rows)} lines"], 0
    problems, filled = [], 0
    for n, (row, want) in enumerate(zip(sheet, states), start=1):
        if not any((row.get(k) or "").strip() for k in ("bids_after", "asks_after", "traded_so_far")):
            continue                                            # not filled in yet: say nothing
        filled += 1
        try:
            bids = parse_side(row.get("bids_after"))
            asks = parse_side(row.get("asks_after"))
            traded = int((row.get("traded_so_far") or "").strip())
        except ValueError as exc:
            problems.append(f"line {n}: {exc}")
            continue
        if (bids, asks, traded) != want:
            diffs = []
            if bids != want[0]:
                diffs.append("bids_after")
            if asks != want[1]:
                diffs.append("asks_after")
            if traded != want[2]:
                diffs.append("traded_so_far")
            problems.append(f"line {n} ({row.get('input', '').strip()}): wrong {', '.join(diffs)}")
    return problems, filled


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("sheet", nargs="?", default=str(HERE / "worksheet.csv"))
    ap.add_argument("--orders", default=str(HERE / "orders.txt"))
    a = ap.parse_args()
    problems, filled = check(a.sheet, a.orders)
    if filled == 0 and not problems:
        print("Nothing filled in yet. Work the ten lines by hand first, then run this again.")
        return 1
    if problems:
        print("First line where your book differs: " + problems[0])
        for p in problems[1:]:
            print("  also: " + p)
        print("Redraw the book just BEFORE that line and replay it slowly.")
        return 1
    print(f"All {filled} filled-in lines are correct." +
          ("" if filled == 10 else f" ({10 - filled} lines still to do.)"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
