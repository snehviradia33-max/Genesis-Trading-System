"""Validator's helper: try to break the lab program (Guide 01, section 7).

    python break_tests.py                          # tests the Python program, run.py
    python break_tests.py --cmd "./demo"           # tests the C++ program (Windows: ".\\demo.exe")
    python break_tests.py --md                     # also print a table to paste into VALIDATION.md

Each test changes ONE thing in a temporary copy of lab_prices.csv (your file is never
touched), predicts the answer FIRST using the formula from the guide, then runs the
program and compares. The expected values here are computed independently of run.py,
from:   final equity = C + n*(S - B) - fee*n*(B + S)

This automates the arithmetic. It does not replace thinking: the validator should still
read the code and look for things these tests cannot see.
"""
from __future__ import annotations

import argparse
import os
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = (HERE / "lab_prices.csv").read_text(encoding="utf-8").strip().splitlines()
# BASE[0] is the header; BASE[1..5] are days 1..5
START_CASH, QTY, FEE = 1000.0, 5, 0.001


def split_cmd(cmd, posix=None):
    """Split a command string into argv. On Windows shlex keeps the quote characters
    inside each token, which breaks paths like "D:\\My Folder\\python.exe", so strip them."""
    posix = (os.name != "nt") if posix is None else posix
    out = []
    for t in shlex.split(cmd, posix=posix):
        if len(t) >= 2 and t[0] == t[-1] and t[0] in "\"'":
            t = t[1:-1]
        out.append(t)
    return out


def expected_final(cash, n, buy_open, sell_open, fee=FEE):
    """Guide's closed form for: buy n at buy_open, sell n at sell_open, fee on both."""
    return cash + n * (sell_open - buy_open) - fee * n * (buy_open + sell_open)


def run_program(cmd, csv_lines, extra_args=()):
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp) / "prices.csv"
        p.write_text("\n".join(csv_lines) + "\n", encoding="utf-8")
        argv = split_cmd(cmd) + ["--prices", str(p), *extra_args]
        r = subprocess.run(argv, cwd=HERE, capture_output=True, text=True)
    return r.returncode, r.stdout.strip().splitlines(), r.stderr.strip()


def last_equity(lines):
    return float(lines[-1].split()[5])


def with_row(day, date=None, open_=None, close=None):
    """BASE with one row changed. day is 1-5."""
    rows = list(BASE)
    d, o, c = rows[day].split(",")
    rows[day] = ",".join([date or d, str(open_ if open_ is not None else o),
                          str(close if close is not None else c)])
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--cmd", default=f'"{sys.executable}" run.py')
    ap.add_argument("--md", action="store_true", help="print a markdown table for VALIDATION.md")
    a = ap.parse_args()
    results = []

    def record(name, change, should, ok, got):
        results.append((name, change, should, "PASS" if ok else "FAIL", got))

    # baseline: the program must reproduce expected.txt before we break anything
    code, base_lines, _ = run_program(a.cmd, BASE)
    expected_txt = (HERE / "expected.txt").read_text().strip().splitlines()
    record("Baseline", "nothing", "output equals expected.txt",
           code == 0 and base_lines == expected_txt, f"exit {code}")

    # A: fee rate 0 -> 1040.00
    code, lines, err = run_program(a.cmd, BASE, ["--fee", "0"])
    want = expected_final(START_CASH, QTY, 102, 110, fee=0)
    record("A", "fee rate = 0", f"final equity {want:.2f}",
           code == 0 and abs(last_equity(lines) - want) < 0.005,
           lines[-1] if lines else err)

    # B: every open and close = 100 -> 999.00
    rows = ["date,open,close"] + [f"{BASE[i].split(',')[0]},100,100" for i in range(1, 6)]
    code, lines, err = run_program(a.cmd, rows)
    want = expected_final(START_CASH, QTY, 100, 100)
    record("B", "all prices = 100", f"final equity {want:.2f} (only fees)",
           code == 0 and abs(last_equity(lines) - want) < 0.005, lines[-1] if lines else err)

    # C: only the last open 110 -> 90. Days 1-4 must NOT change (no peeking at the future)
    code, lines, err = run_program(a.cmd, with_row(5, open_=90))
    want = expected_final(START_CASH, QTY, 102, 90)
    ok = (code == 0 and abs(last_equity(lines) - want) < 0.005
          and lines[:4] == base_lines[:4])
    record("C", "last open 110 -> 90", f"days 1-4 unchanged; final equity {want:.2f}",
           ok, lines[-1] if lines else err)

    # D: day 3 close = 0 -> stops with "Bad price on 2026-01-07"
    code, lines, err = run_program(a.cmd, with_row(3, close=0))
    bad_date = BASE[3].split(",")[0]
    record("D", "day 3 close = 0", f'stops with "Bad price on {bad_date}"',
           code != 0 and f"Bad price on {bad_date}" in err,
           f"exit {code}; {err or 'no message'}"
           + ("; printed nothing (cleaner than required)" if not lines else ""))

    # E: day 2 line copied twice -> must stop with a clear message
    rows = list(BASE)
    rows.insert(2, BASE[2])
    code, lines, err = run_program(a.cmd, rows)
    record("E", "day 2 row appears twice", "stops with a clear message",
           code != 0 and len(err) > 10, f"exit {code}; {err or 'no message'}")

    # E2: dates out of order -> must stop
    rows = list(BASE)
    rows[1], rows[2] = rows[2], rows[1]
    code, lines, err = run_program(a.cmd, rows)
    record("E2", "days 1 and 2 swapped", "stops: dates must be oldest first",
           code != 0 and len(err) > 10, f"exit {code}; {err or 'no message'}")

    # F: not enough cash for the buy (needs 510.51, have 100) -> must stop, not go negative
    code, lines, err = run_program(a.cmd, BASE, ["--cash", "100"])
    record("F", "starting cash 100", "stops: not enough cash (cash never negative)",
           code != 0 and len(err) > 10, f"exit {code}; {err or 'no message'}")

    # G: a text price -> must stop with a clear message
    rows = with_row(2, open_="abc")
    code, lines, err = run_program(a.cmd, rows)
    record("G", "day 2 open = abc", "stops with a clear message",
           code != 0 and len(err) > 10, f"exit {code}; {err or 'no message'}")

    # H: negative shares would be a short sale (selling shares you do not own) -> must stop
    code, lines, err = run_program(a.cmd, BASE, ["--shares", "-5"])
    record("H", "shares = -5", "stops: no selling shares you do not own",
           code != 0 and len(err) > 10, f"exit {code}; {err or 'no message'}")

    # I: sell day before buy day -> must stop
    code, lines, err = run_program(a.cmd, BASE, ["--buy-day", "4", "--sell-day", "2"])
    record("I", "sell day before buy day", "stops with a clear message",
           code != 0 and len(err) > 10, f"exit {code}; {err or 'no message'}")

    width = max(len(r[1]) for r in results)
    print(f"{'Test':<9}{'Change':<{width + 2}}{'Result':<7}What you should get / what happened")
    for name, change, should, res, got in results:
        print(f"{name:<9}{change:<{width + 2}}{res:<7}{should}  |  {got}")
    failed = [r for r in results if r[3] == "FAIL"]
    print(f"\n{len(results) - len(failed)}/{len(results)} passed")

    if a.md:
        print("\n| Test | Change | Should get | Result | What happened |\n|---|---|---|---|---|")
        for name, change, should, res, got in results:
            print(f"| {name} | {change} | {should} | {res} | {got} |")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
