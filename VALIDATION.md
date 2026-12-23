# VALIDATION LOG

One entry per component per checkpoint. The VALIDATOR fills in the checks and signs;
the builder never signs their own entry.

## Data pipeline

| | |
|---|---|
| **Builder / validator** | @snehviradia33-max / @SnehaChoraria |
| **Built (UTC)** | 2026-12-17 18:01 |
| **Data period** | 2021-12-01 to 2026-11-30 |
| **Dataset** | 60 stocks · 69,697 rows |
| **Universe** | Seed 42 · 20 large-, 20 mid-, 20 small-cap stocks |
| **Sources** | NSE bhavcopy for prices; Yahoo Finance as the second source |
| **Corporate actions** | 0 applied; no action files were available. Source download dates are not recorded yet. |
| | |


### Existing build findings

The current build report shows 54 unresolved flags. The second-source comparison found 16 matches, 3 dates with no Yahoo Finance bar, and 1 mismatch. No corporate actions were applied because no action files were available.

**Status: Blocked — not signed off.** See the [validation summary](data/logs/validation_summary.md) and [second-source report](data/logs/second_source_report.csv).

| Check done by validator                                           | Result | Notes |
|-------------------------------------------------------------------|--------|-------|
| Rebuild from a clean clone using `data/README.md`|Not run | Record the command, date, and commit |
| Verify one split or bonus adjustment by hand    | Blocked | No corporate-action files were available |
| Review 20 rows against the second source|Pending | Review the existing comparison report |
| Resolve all data flags    | Blocked | 54 flags remain unresolved |
| Confirm review items are handled in `manual_actions.csv` | Blocked | Both files have no data rows; verify the corporate-action source was collected |
| Confirm the `prices.csv` schema    |Not run | Expected columns: `date,ticker,open,high,low,close,volume` |

### Sign-off

**Validator:** Pending  
**Date:**  
**Commit reviewed:**

## Template for later entries
Copy the block above for backtester/, exchange/, bots/, research/.

## backtester/lab: Week 1 lab
The detailed log (tests A-E on the practice file, own five days, sign-off) lives in
`backtester/lab/VALIDATION.md` and `backtester/lab_own/VALIDATION.md`.
- Builder: @        Validator: @        Signed: (yes/no, date)

