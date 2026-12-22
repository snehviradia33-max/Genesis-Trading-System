# Backtesting lab validation

**Program author:** @snehviradia33-max  
**Validator:** @SnehaChoraria  
**Date tested:** 2026-12-18  
**Scope:** Five-day practice lab in Python and C++17

## Commands run

Python:

```bash
python3 break_tests.py
```

C++17:

```bash
g++ -std=c++17 run.cpp -o demo
python3 break_tests.py --cmd "./demo"
```

## Tests A–E on the practice file

Both runs passed all 11 checks.

| Test | Change | Expected result | Python | C++17 | What happened |
|---|---|---|---|---|---|
| A | Fee rate = 0 | Final equity 1040.00 | PASS | PASS | Final equity was 1040.00 |
| B | Every open and close = 100 | Final equity 999.00 | PASS | PASS | Final equity was 999.00 |
| C | Last open 110 → 90 | Days 1–4 unchanged; final equity 939.04 | PASS | PASS | Days 1–4 were unchanged; final equity was 939.04 |
| D | Day 3 close = 0 | Stops with “Bad price on 2026-01-07” | PASS | PASS | Stopped with the expected bad-price message |
| E | Day 2 row appears twice | Stops with a clear message | PASS | PASS | Stopped because 6 rows were found instead of 5 |
| Extras | Swap days; starting cash 100; non-numeric price; negative shares; sell before buy | Stops with a clear message | PASS | PASS | Each invalid case stopped with a clear message |
| | |

**Hand check — Test A:** With fees set to 0, starting cash of 1000, buying 5 shares at 102, and selling them at 110:

`1000 - (5 × 102) + (5 × 110) = 1040.00`

This matches the program’s final equity of **1040.00**.

## Own five days

| Check | Result | Notes |
|---|---|---|
| Final equity worked out on a calculator = last line of actual.txt, to the paisa | PASS| C=1000.00, n=10, B=69.75, S=65.60; calculated 957.15, matching the last line of actual.txt |
| Cash never negative with the chosen starting cash |PASS |Lowest cash balance was 301.80 after buying  |
| No split or bonus inside the five days |Pending | No corporate actions available to check|
| Prices match the NSE file (spot-check two days) | Pending| Original NSE raw files are not available locally|

## What I did NOT check

- I could not verify whether a split or bonus occurred during these five days because the corporate-action files are not available in this repo snapshot.
- I could not spot-check the prices against the original NSE files because the raw NSE files are not available locally.

## Sign-off

Validator: **@SnehaChoraria** — **Pending**  
Date: **Pending**