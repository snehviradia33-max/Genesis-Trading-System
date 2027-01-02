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

## Portfolio Backtesting Lab

| | |
|---|---|
| **Builder / validator** | @SnehaChoraria / @snehviradia33 |
| **Date validated** | 2026-12-30 |
| **Component** | Multi-stock Portfolio Backtesting Lab |
| **Location** | `backtester/portfolio_lab/` |
| **Validation scope** | Independent functional and output validation |
| **Validation environment** | Python 3.13.5 |

### Current validation findings

The newly added Portfolio Backtesting Lab was independently validated against its supplied test cases, expected outputs and manual worksheet.

The portfolio engine successfully passed all 11 supplied verification scenarios and the additional look-ahead bias check. The base scenario also matched its expected output exactly.

The validation covered the overall correctness of portfolio execution, allocation handling, transaction-cost accounting, cash management, deterministic behaviour and historical-data usage.

No code modifications were required during this validation.

The repository-wide pytest suite did not finish within the available execution time and is therefore not included as a successful validation result.

**Status: Signed off by @snehviradia33 on 2026-12-30.**

| Check done by validator | Result | Notes |
|---|---|---|
| Portfolio engine functional verification | Complete | All 11 supplied scenario checks passed. |
| Independent output verification | Complete | Base scenario matched the supplied expected output exactly. |
| Portfolio accounting and execution | Reviewed | Allocation, execution ordering, transaction costs and cash constraints passed the supplied checks. |
| Historical-data correctness | Reviewed | Look-ahead bias verification passed. |
| Deterministic behaviour | Complete | Shuffled-input verification passed. |
| Validation documentation | Complete | Detailed findings recorded in `backtester/portfolio_lab/VALIDATION.md`. |
| Repository-wide test suite | Not completed | Execution exceeded the available 200-second timeout. |

### Sign-off

Validator: **@snehviradia33** — **Signed off**

Date: **2026-12-30**


## Component validation logs

- **Data pipeline:** See the validation records and supporting reports in `data/`.
- **Backtester:** [backtester/VALIDATION.md](backtester/VALIDATION.md) — Week 1 practice and own-data validation.
- **Portfolio Backtesting Lab:** [backtester/portfolio_lab/VALIDATION.md](backtester/portfolio_lab/VALIDATION.md) — Detailed independent validation of the newly added multi-stock portfolio backtester, signed off by @snehviradia33 on 2026-12-30.
- **Exchange:** [exchange/book_lab/VALIDATION.md](exchange/book_lab/VALIDATION.md) — Week 1 Guide 02 validation.
- **Bots and research:** Add validation records when those components are validated.

- **Backtester:** [backtester/VALIDATION.md](backtester/VALIDATION.md) — Week 1 practice and own-data checks signed by @SnehaChoraria on 2026-12-24.
- **Exchange:** [exchange/book_lab/VALIDATION.md](exchange/book_lab/VALIDATION.md) — Week 1 Guide 02 checks passed in Python and C++17; signed off by @SnehaChoraria on 2026-12-24.
- **Bots and research:** Add validation records when those components are validated.
