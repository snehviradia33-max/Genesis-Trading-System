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
| No split or bonus inside the five days |PASS | 1:1 bonus ex-date was 2024-03-20, outside the window; 2024-05-31 was a dividend record date.|
| Prices match the NSE file (spot-check two days) |PASS| Raw NSE rows match ADVANIHOTR EQ open/close on 2024-05-31 and 2024-06-05.|

## What I did NOT check
No additional checks beyond those listed above.

## Sign-off

## Backtester Validation Log 2

# Validation log

**Validator:** @snehviradia33  
**Date:** 2026-12-30  
**Commit:** Not available in supplied archive  
**Language and version:** Python 3.13.5  
**Run command:** `python verify.py python engine.py`

## Scope of validation

Independent validation of the newly added Portfolio Backtesting Lab.

The validation covers the multi-stock portfolio engine, portfolio allocation, trade execution, transaction costs, available cash management, deterministic processing, input validation and prevention of look-ahead bias.

The validation was performed against the supplied implementation, test fixtures, expected outputs and manual worksheet.

No modifications were made to the implementation during validation.

## Current validation findings

The supplied portfolio verification suite passed all 11 scenario checks and the additional look-ahead bias check.

The base scenario produced exactly the same output as the supplied expected output.

The implementation correctly handled the supplied cases involving cash constraints, duplicate and missing data, overweight allocations, shuffled input, transaction fees, slippage and strategy execution.

No failures requiring an implementation fix were identified.

## Tests and validation results

Write predictions before running each case.

| Case | My prediction | What the engine printed | Pass/Fail |
|---|---|---|---|
| Six days by hand (`worksheet.csv`) | Final equity 1063.93 | Final equity 1063.9300, matching the worksheet | PASS |
| `tests/base` | Match the expected portfolio output | Matched `expected/base.txt` | PASS |
| `tests/hold` | Maintain the intended buy-and-hold allocation | Matched expected output | PASS |
| `tests/cross` | Execute crossover strategy decisions correctly | Matched expected output | PASS |
| `tests/free` | Zero fees should result in no transaction-fee deductions | Matched expected output | PASS |
| `tests/stress` | Slippage should affect execution prices and portfolio equity | Matched expected output | PASS |
| `tests/shuffle` | Reordering input rows should not change deterministic results | Matched expected output | PASS |
| `tests/cap` | Purchases must respect available cash, including fees | Matched expected output | PASS |
| `tests/future` | Future information must not influence earlier execution | Matched expected output | PASS |
| `tests/duplicate` | Duplicate price rows should stop execution with an error | Engine returned a non-zero exit code | PASS |
| `tests/missing` | Missing price rows should stop execution with an error | Engine returned a non-zero exit code | PASS |
| `tests/overweight` | Overweight allocation should be rejected | Engine returned a non-zero exit code | PASS |
| Changed close, unchanged past (`verify.py`) | Changing a later closing price should not change earlier decisions or fills | Earlier output remained unchanged | PASS |

**Result: All 12 verification checks passed.**

## Hand verification — worksheet.csv

The manually prepared six-day worksheet was checked against the engine's portfolio accounting.

| Check | Result | Notes |
|---|---|---|
| Final equity | PASS | Worksheet final equity was 1063.93. |
| Engine comparison | PASS | Engine produced 1063.9300. |
| Expected output comparison | PASS | Base scenario matched the supplied expected output exactly. |

The final portfolio equity calculated by the engine agrees with the manually prepared worksheet.

## Portfolio scenario comparison

The following final equity values were reproduced during validation:

| Scenario | Final equity | Result |
|---|---:|---|
| Base | 1063.9300 | PASS |
| Buy and hold | 1007.2000 | PASS |
| Crossover | 930.8490 | PASS |
| Stress | 1059.7901 | PASS |

The stress scenario was also checked with transaction fees and slippage enabled.

## Functional checks

| Check | Result | Notes |
|---|---|---|
| Shared cash management | PASS | Shared cash is maintained across portfolio holdings. |
| Whole-share allocation | PASS | Target quantities are rounded down to whole shares. |
| Sell-before-buy execution | PASS | Sell orders are processed before buy orders. |
| Alphabetical ticker processing | PASS | Tickers are processed in alphabetical order. |
| Transaction fees | PASS | Transaction fees are incorporated into execution accounting. |
| Slippage | PASS | Slippage is accounted for in trade execution. |
| Cash constraints | PASS | Purchases are restricted by available cash, including fees. |
| Daily portfolio valuation | PASS | Portfolio equity is calculated using closing prices. |
| Duplicate input detection | PASS | Duplicate price rows are rejected. |
| Missing input detection | PASS | Missing price rows are rejected. |
| Allocation validation | PASS | Invalid and overweight allocations are rejected. |
| Deterministic processing | PASS | Shuffled input produced the expected result. |
| Look-ahead bias protection | PASS | Later closing-price changes did not alter earlier decisions or fills. |
| Final-day execution rule | PASS | Newly calculated final-day decisions are not executed. |

## Problems found, the fix commit, and the rerun

No implementation failures were identified during the supplied portfolio verification.

No code changes were made by the validator.

All 11 supplied scenario checks and the additional look-ahead bias check passed successfully.

There was therefore no fix commit or implementation rerun required.

## Overall validation result

**Portfolio Backtesting Lab: PASSED**

The portfolio engine passed all supplied verification scenarios and the additional look-ahead bias check.

The base scenario matched the supplied expected output exactly, and the manually prepared worksheet's final equity was reproduced.

The tested portfolio accounting, execution rules, transaction costs, cash constraints and deterministic behaviour produced the expected results.

No implementation fixes were required during this validation.

## Sign-off

**Validator:** @snehviradia33 — **Signed off**

**Date:** 2026-12-30

Validator: **@SnehaChoraria** — **Signed off**

Date: **2026-12-24**
