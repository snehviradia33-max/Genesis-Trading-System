# VALIDATION LOG

One entry per component per checkpoint. The VALIDATOR fills in the checks and signs;
the builder never signs their own entry.

## data/ — Week 1
- Builder:            @snehviradia33-max
- Validator:          @snehachoraria
- Dataset built on:   (copy `built_at_utc` from data/clean/build_info.json)
- Source(s) and why:  NSE bhavcopy (prices) + NSE corporate actions (splits/bonus); as 2nd source
- Universe method:    see data/README.md (seed 42, 20 large / 20 mid / 20 small)

| Check done by validator                                           | Result | Notes |
|-------------------------------------------------------------------|--------|-------|
| Rebuilt from a clean clone using only the README                  |        |       |
| Adjusted ONE split by hand; matches `adj_factor` in the table     |        | ticker/date: |
| Compared 20 random rows with a second source                      |        | see data/logs/second_source_report.csv |
| Every flag in data/logs/validation_flags.csv has a resolution     |        | unresolved count: |
| corporate_actions_review.csv items handled in manual_actions.csv  |        |       |
| prices.csv has exactly: date,ticker,open,high,low,close,volume    |        |       |

Validator sign-off: @            Date:

## Template for later entries
Copy the block above for backtester/, exchange/, bots/, research/.

## backtester/lab: Week 1 lab
The detailed log (tests A-E on the practice file, own five days, sign-off) lives in
`backtester/lab/VALIDATION.md` and `backtester/lab_own/VALIDATION.md`.
- Builder: @        Validator: @        Signed: (yes/no, date)
