# Validation — Week 1 lab

Written by the VALIDATOR (the teammate who did not write the program).
Change one thing at a time. Work out the answer BEFORE running. Put the file back afterwards.

- Program author: **@**
- Validator: **@**
- Language tested: **Python / C++**
- Date: **YYYY-MM-DD**

## Tests A–E on the practice file

`python break_tests.py --md` runs these and prints a table you can paste in. Do at least
one by hand too, so you know what the tool is checking.

| Test | Change | Should get | Result | What happened |
|---|---|---|---|---|
| A | fee rate = 0 | final equity 1040.00 | | |
| B | every open and close = 100 | final equity 999.00 | | |
| C | last open 110 → 90 | days 1–4 unchanged; final equity 939.04 | | |
| D | day 3 close = 0 | stops with "Bad price on 2026-01-07" | | |
| E | day 2 row appears twice | stops with a clear message | | |
| extras | swapped days; cash 100; text price | stop with a clear message | | |

## Own five days

| Check | Result | Notes |
|---|---|---|
| Final equity worked out on a calculator = last line of actual.txt, to the paisa | | C=, n=, B=, S= |
| Cash never negative with the chosen starting cash | | |
| No split or bonus inside the five days | | |
| Prices match the NSE file (spot-check two days) | | |

## What I did NOT check

(Write it down. An honest gap is better than a silent one.)

## Sign-off

Validator: **@**          Date: **YYYY-MM-DD**
