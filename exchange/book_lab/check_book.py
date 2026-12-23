"""Validator's tool: run an order-book program on the main case and every test folder.

    python check_book.py                          # tests the Python program, book.py
    python check_book.py --cmd "./demo"           # tests the C++ build (Windows: ".\\demo.exe")
    python check_book.py --cmd "python mybook.py" # tests ANY program that follows the guide
    python check_book.py --only fifo              # just one folder
    python check_book.py --md                     # also print a table for VALIDATION.md

For each case it goes INTO the folder (so the program reads that folder's orders.txt, as the
guide says), runs the program, and compares its output with that folder's expected.txt.

It ALSO checks the program's output against the rules, using only orders.txt (not expected.txt):
  * every order's shares add up: requested = filled + expired + cancelled + still open
  * every FILL happens at the WAITING order's own price
  * no buyer pays more than their limit, no seller gets less than theirs
  * at the end the best bid is below the best ask
So a program can be caught even on a test whose expected.txt is wrong or missing.

Write your PREDICTION for each folder in VALIDATION.md BEFORE you run this.
"""
from __future__ import annotations

import argparse
import os
import shlex
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

WHAT_IT_CATCHES = {
    "main": "the guide's ten orders (section 4)",
    "empty": "a market order on an empty book that waits instead of expiring",
    "no_cross": "a buyer who trades above their limit",
    "fifo": "the wrong order winning a tie at the same price",
    "levels": "a seller who trades below their limit",
    "cancel": "cancelling the same order twice, or reusing an ID",
    "sweep": "filling a whole order at one price instead of walking through several",
    "my_test": "your own test",
}


def split_cmd(cmd, posix=None):
    """Split a command into argv. On Windows shlex keeps the quote marks inside each piece,
    which breaks paths with spaces such as "D:\\My Folder\\python.exe", so strip them."""
    posix = (os.name != "nt") if posix is None else posix
    out = []
    for t in shlex.split(cmd, posix=posix):
        if len(t) >= 2 and t[0] == t[-1] and t[0] in "\"'":
            t = t[1:-1]
        out.append(t)
    return out


def resolve(cmd):
    """Make pieces of the command that name files in this folder (book.py, ./demo) absolute,
    because each case runs from inside its own folder."""
    argv = split_cmd(cmd)
    for i, token in enumerate(argv):
        if i > 0 or "/" in token or "\\" in token:
            candidate = HERE / token
            if not token.startswith("-") and candidate.is_file():
                argv[i] = str(candidate)
    return argv


# ----------------------------------------------------------------------- independent rule checks
def read_rows(orders_text):
    rows = []
    for line in orders_text.splitlines():
        p = line.split()
        if p:
            rows.append(p)
    return rows


def rule_errors(orders_text, output_lines):
    """Check the program's output against the rules, using only the input file."""
    errs = []
    info, seen = {}, set()                       # id -> (side, limit price or None, shares requested)
    for p in read_rows(orders_text):
        if p[0] in ("L", "M") and p[1] not in seen:      # a reused ID is rejected, never counted
            seen.add(p[1])
            info[p[1]] = (p[2], int(p[3]) if p[0] == "L" else None, int(p[4]))
    tally = {i: {"filled": 0, "expired": 0, "cancelled": 0, "open": 0} for i in info}
    open_orders = []
    for line in output_lines:
        w = line.split()
        if not w or w[0] == "#":
            continue
        try:
            if w[0] == "FILL":
                inc, rest, price, n = w[1], w[2], int(w[3]), int(w[4])
                tally[inc]["filled"] += n
                tally[rest]["filled"] += n
                if info[rest][1] is not None and price != info[rest][1]:
                    errs.append(f"{line}: must trade at the waiting order's price {info[rest][1]}")
                buyer, seller = (inc, rest) if info[inc][0] == "B" else (rest, inc)
                if info[buyer][1] is not None and price > info[buyer][1]:
                    errs.append(f"{line}: buyer {buyer} pays {price}, above their limit {info[buyer][1]}")
                if info[seller][1] is not None and price < info[seller][1]:
                    errs.append(f"{line}: seller {seller} gets {price}, below their limit {info[seller][1]}")
                if info[inc][0] == info[rest][0]:
                    errs.append(f"{line}: two {info[inc][0]} orders cannot trade with each other")
            elif w[0] == "EXPIRE":
                tally[w[1]]["expired"] += int(w[2])
            elif w[0] == "CANCEL":
                tally[w[1]]["cancelled"] += int(w[2])
            elif w[0] == "OPEN":
                tally[w[1]]["open"] += int(w[4])
                open_orders.append((w[2], int(w[3])))
        except (KeyError, ValueError, IndexError):
            errs.append(f"cannot understand this line: {line}")
    for oid, t in tally.items():
        total = sum(t.values())
        if total != info[oid][2]:
            errs.append(f"order {oid}: asked for {info[oid][2]} shares but filled {t['filled']} + "
                        f"expired {t['expired']} + cancelled {t['cancelled']} + open {t['open']} = {total}")
    bids = [p for s, p in open_orders if s == "B"]
    asks = [p for s, p in open_orders if s == "S"]
    if bids and asks and max(bids) >= min(asks):
        errs.append(f"at the end best bid {max(bids)} is not below best ask {min(asks)}: they should have traded")
    return errs


# ----------------------------------------------------------------------- running cases
def cases():
    out = [("main", HERE)]
    tests = HERE / "tests"
    if tests.is_dir():
        out += [(p.name, p) for p in sorted(tests.iterdir()) if (p / "orders.txt").exists()]
    return out


def first_difference(got, want):
    for i in range(max(len(got), len(want))):
        g = got[i] if i < len(got) else "(no more lines)"
        w = want[i] if i < len(want) else "(no more lines)"
        if g != w:
            return f"line {i + 1}: expected {w!r}, got {g!r}"
    return ""


def run_case(argv, folder):
    r = subprocess.run(argv, cwd=folder, capture_output=True, text=True)
    got = [x.rstrip() for x in r.stdout.splitlines()]
    want = [x.rstrip() for x in (folder / "expected.txt").read_text().splitlines()]
    problems = []
    if r.returncode != 0:
        problems.append(f"program exited with {r.returncode}: {r.stderr.strip() or 'no message'}")
    diff = first_difference(got, want)
    if diff:
        problems.append("first difference at " + diff)
    problems += rule_errors((folder / "orders.txt").read_text(), got)
    return not problems, problems


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--cmd", default=f'"{sys.executable}" book.py')
    ap.add_argument("--only", help="run just this folder, e.g. fifo")
    ap.add_argument("--md", action="store_true")
    a = ap.parse_args()
    argv = resolve(a.cmd)
    results = []
    for name, folder in cases():
        if a.only and name != a.only:
            continue
        if not (folder / "expected.txt").exists():
            results.append((name, False, ["no expected.txt in this folder"]))
            continue
        ok, problems = run_case(argv, folder)
        results.append((name, ok, problems))

    print(f"{'Case':<10}{'Result':<8}What it catches")
    for name, ok, problems in results:
        print(f"{name:<10}{'PASS' if ok else 'FAIL':<8}{WHAT_IT_CATCHES.get(name, '')}")
        for p in problems:
            print(f"            - {p}")
    failed = [r for r in results if not r[1]]
    print(f"\n{len(results) - len(failed)}/{len(results)} passed")
    if a.md:
        print("\n| Case | What it catches | Result | If it failed: first difference |\n|---|---|---|---|")
        for name, ok, problems in results:
            print(f"| {name} | {WHAT_IT_CATCHES.get(name, '')} | {'PASS' if ok else 'FAIL'} | "
                  f"{'; '.join(problems)[:200]} |")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
