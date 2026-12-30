# VALIDATION LOG

One entry per component per checkpoint. The VALIDATOR fills in the checks and signs;
the builder never signs their own entry.

## Data pipeline

| | |
|---|---|
| **Builder / validator** | @snehviradia33-max / @SnehaChoraria |
| **Built (UTC)** | 2026-12-23 10:15 |
| **Data period** | 2021-12-01 to 2026-11-30 |
| **Dataset** | 60 stocks · 71,609 rows |
| **Universe** | Seed 42 · 20 large, 20 mid, 20 small-cap stocks |
| **Sources** | NSE bhavcopy for prices; Yahoo Finance as the second source |
| **Corporate actions** | 10 applied; source download dates are not recorded |

### Current build findings

At the previous validation checkpoint, 54 flags were unresolved. After the parser began keeping both EQ and BE rows, the CUPID split and bonus actions were added, and the remaining findings were reviewed and recorded in `data/reference/flag_resolutions.csv`, the rebuilt dataset has 9 flags and 0 unresolved. The 54 figure is from the earlier build; it is not the current flag count.

The current build has 9 validation flags, all with recorded resolutions. The second-source comparison found 18 matching rows, 2 dates with no Yahoo Finance bar, and no mismatches.

The CUPID and THEMISMED split checks passed. BBOX’s 5-for-1 split is confirmed by [NSE](https://archives.nseindia.com/content/circulars/CML52107.pdf). The residual adjusted ex-date move was +19.95% and was reviewed and left unchanged; no additional corporate action was added.

See [corporate action source records](data/reference/corporate_action_sources.md).

**Status: Signed off by @SnehaChoraria on 2026-12-24.** See the [validation summary](data/logs/validation_summary.md), [diagnosis](data/logs/diagnosis.md), and [second-source report](data/logs/second_source_report.csv).

| Check done by validator | Result | Notes |
|---|---|---|
| Rebuild from a clean clone using `data/README.md` | Complete | Fresh clone of `main` at `4570518`; on 2026-12-23 ran `python -m data.nse_download --start 2021-12-01 --end 2026-11-30`, `python -m data.build`, and `python -m data.second_source`. Result: 71,609 rows, 60 stocks, 1,233 trading days. |
| Verify one split or bonus adjustment by hand | Reviewed | CUPID and THEMISMED passed. NSE confirms BBOX factor 5; the adjusted ex-date move was +19.95% and was reviewed and left unchanged. |
| Review 20 rows against the second source | Reviewed | 18 matched, 2 had no Yahoo Finance bar, and 0 mismatched |
| Resolve all data flags | Complete | 9 current flags; 0 unresolved; individual reasons are in `data/reference/flag_resolutions.csv` |
| Confirm corporate actions in `manual_actions.csv` | Reviewed | 10 applied; these records were checked against the linked exchange/company filings |
| Confirm the `prices.csv` schema | Confirmed | Columns are `date,ticker,open,high,low,close,volume` |
### Sign-off

Validator: **@SnehaChoraria** — **Signed off**
Date: **2026-12-24**

# Validation log No.2

**Validator:** @snehviradia33  
**Date:** 2026-12-30  
**Commit:** Adding Portfolio Backtester 
**Language and version:** Python 3.13.5  
**Run command:** `python verify.py python engine.py`

## Scope of validation

Independent validation of the Portfolio Backtesting Lab, including the multi-stock backtesting engine, portfolio allocation, execution logic, transaction costs, cash management, input validation, deterministic output and look-ahead bias protection.

The validation covered the supplied test cases, expected outputs, strategy scenarios and the manually prepared worksheet.

The validation was performed against the supplied project files without modifying the engine or expected test outputs.

## Tests and validation findings

| Case | My prediction | What the engine printed | Pass/Fail |
|---|---|---|---|
| Six days by hand (`worksheet.csv`) | Final equity 1063.93 | Final equity 1063.9300, matching the worksheet | PASS |
| `tests/base` | Match the expected daily fills, cash and equity | Output matched `expected.txt` | PASS |
| `tests/hold` | Maintain the intended buy-and-hold allocation | Output matched `expected.txt` | PASS |
| `tests/cross` | Execute crossover allocation decisions without using future prices | Output matched `expected.txt` | PASS |
| `tests/free` | Zero transaction fees should not introduce additional fee deductions | Output matched `expected.txt` | PASS |
| `tests/stress` | Slippage should affect execution prices and final equity | Output matched `expected.txt` | PASS |
| `tests/shuffle` | Changing input row order should not change deterministic output | Output matched `expected.txt` | PASS |
| `tests/cap` | Purchases should respect the available cash limit, including fees | Output matched `expected.txt` | PASS |
| `tests/future` | Future-dated decisions should not be used for earlier execution | Output matched `expected.txt` | PASS |
| `tests/duplicate` | Duplicate price rows should stop execution with an error | Engine returned a non-zero exit code | PASS |
| `tests/missing` | Missing price rows should stop execution with an error | Engine returned a non-zero exit code | PASS |
| `tests/overweight` | Allocations exceeding 100% should stop execution with an error | Engine returned a non-zero exit code | PASS |
| Changed close, unchanged past (`verify.py`) | Changing a later closing price should not change earlier signals or fills | Earlier output remained unchanged; later strategy signals changed as expected | PASS |

**Overall portfolio verification: All 12 checks passed.**

The verification consisted of 11 individual scenario checks and one additional look-ahead bias check.

## Hand verification – worksheet.csv

The manually prepared worksheet was reviewed against the portfolio engine's expected accounting behaviour.

The worksheet records six daily portfolio states.

| Date | Worksheet equity |
|---|---:|
| 2026-01-05 | 1000.000 |
| 2026-01-06 | 1025.298 |
| 2026-01-07 | 1052.566 |
| 2026-01-08 | 1088.566 |
| 2026-01-09 | 1063.930 |
| 2026-01-12 | 1063.930 |

The final equity recorded in the worksheet is ₹1063.930.

The engine's base scenario also produces:

```text
DAY 2026-01-12 1063.9300 1063.9300
```

The final equity therefore matches the manually prepared worksheet.

The base scenario's complete output was also compared against `expected/base.txt` using `diff -u`. No differences were reported.

**Result: PASS**

## Portfolio scenario verification

The four main portfolio scenarios were executed and their final equity values were checked against the documented expected results.

| Scenario | Expected equity | Actual equity | Result |
|---|---:|---:|---|
| Base | 1063.9300 | 1063.9300 | PASS |
| Buy and hold | 1007.2000 | 1007.2000 | PASS |
| Moving-average crossover | 930.8490 | 930.8490 | PASS |
| Stress | 1059.7901 | 1059.7901 | PASS |

The stress scenario uses a 0.2% slippage rate in addition to the 0.1% transaction fee.

All four scenarios produced the documented final equity values.

## Functional checks

| Check | Result | Notes |
|---|---|---|
| Shared cash balance | PASS | Portfolio accounting uses a common cash balance across stocks. |
| Whole-share execution | PASS | Target quantities are rounded down to whole shares. |
| Sell-before-buy execution | PASS | Sell orders are processed before buy orders. |
| Alphabetical execution | PASS | Tickers are processed in sorted alphabetical order. |
| Transaction fees | PASS | Fees are included in trade accounting. |
| Slippage | PASS | Execution prices account for the configured slippage. |
| Cash constraint | PASS | Buy quantities are restricted by available cash, including fees. |
| Daily equity calculation | PASS | Equity is calculated using closing prices. |
| Duplicate price detection | PASS | Duplicate date/ticker rows are rejected. |
| Missing price detection | PASS | Incomplete daily price grids are rejected. |
| Allocation validation | PASS | Negative and overweight allocations are rejected. |
| Deterministic execution | PASS | Shuffled input test produced the expected output. |
| Look-ahead protection | PASS | Changing a later close did not modify earlier decisions or fills. |
| Final-day execution rule | PASS | The final day's newly calculated decisions are not executed. |

## Problems found, the fix commit, and the rerun

No failures were observed in the portfolio verification cases executed during this validation.

No engine modifications or fix commits were made by the validator.

The supplied engine passed all 11 scenario tests and the additional look-ahead bias check.

## Overall validation result

**Portfolio Backtesting Lab: PASSED**

All supplied Python portfolio verification scenarios passed.

The engine matched the expected base output, reproduced the four documented scenario results and passed the look-ahead bias check.

No code changes were necessary during this validation.

## Sign-off

**Validator:** @snehviradia33-max — **Signed off**

**Date:** 2026-12-30


- **Backtester:** [backtester/VALIDATION.md](backtester/VALIDATION.md) — Week 1 practice and own-data checks signed by @SnehaChoraria on 2026-12-24.
- **Exchange:** [exchange/book_lab/VALIDATION.md](exchange/book_lab/VALIDATION.md) — Week 1 Guide 02 checks passed in Python and C++17; signed off by @SnehaChoraria on 2026-12-24.
- **Bots and research:** Add validation records when those components are validated.
