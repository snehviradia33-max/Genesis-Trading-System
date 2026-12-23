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

The CUPID and THEMISMED split checks passed. BBOX’s 5-for-1 split is confirmed by [NSE](https://archives.nseindia.com/content/circulars/CML52107.pdf). The residual adjusted ex-date move of +19.95% was reviewed and left unchanged; no additional corporate action was added.

See [corporate action source records](data/reference/corporate_action_sources.md).

**Status: Pending validator review and sign-off.** See the [validation summary](data/logs/validation_summary.md), [diagnosis](data/logs/diagnosis.md), and [second-source report](data/logs/second_source_report.csv).

| Check done by validator | Result | Notes |
|---|---|---|
| Rebuild from a clean clone using `data/README.md` | Pending | Run after the changes are committed; record the command, date, and commit |
| Verify one split or bonus adjustment by hand | Reviewed | CUPID and THEMISMED passed. NSE confirms BBOX factor 5; its adjusted ex-date move is +19.95% was reviewed and left unchanged. |
| Review 20 rows against the second source | Reviewed | 18 matched, 2 had no Yahoo Finance bar, and 0 mismatched |
| Resolve all data flags | Complete | 9 current flags; 0 unresolved; individual reasons are in `data/reference/flag_resolutions.csv` |
| Confirm corporate actions in `manual_actions.csv` | Reviewed | 10 applied; these records were checked against the linked exchange/company filings |
| Confirm the `prices.csv` schema | Confirmed | Columns are `date,ticker,open,high,low,close,volume` |
### Sign-off

**Validator:** @SnehaChoraria  
**Date:** Pending  
**Commit reviewed:** Pending

## later entries
for backtester/, exchange/, bots/, research/.

## backtester/lab: Week 1 lab
The detailed log (tests A-E on the practice file, own five days, sign-off) lives in
`backtester/lab/VALIDATION.md` and `backtester/lab_own/VALIDATION.md`.
- Builder: @snehviradia33-max
- Validator: @SnehaChoraria
- Signed: No — reviewed 2026-12-22; two changes pending
