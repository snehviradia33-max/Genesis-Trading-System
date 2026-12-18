# data — NSE daily price pipeline

## What it produces
`data/clean/prices.csv` — Contract 1: `date,ticker,open,high,low,close,volume`
(one row per stock per day, ISO dates, split/bonus-ADJUSTED, not dividend-adjusted).
Also `prices_clean.parquet` (adds raw_* columns and `adj_factor`) and `build_info.json`.

## Sources (fill in)
- Prices: NSE daily bhavcopy, downloaded on ____ . Reason: official, you do the adjustment yourself.
- Corporate actions: NSE Corporate Filings CSVs in `data/reference/corporate_actions/`, downloaded on ____ .
- Second source for validation: Yahoo Finance (`yfinance`, `.NS` tickers).

## Universe (how the stocks were picked)
First 12 months of the window only (so later-delisted stocks can be included), stocks trading
>= 90% of days and >= Rs 50 lakh average daily traded value, three equal buckets by traded
value (large/mid/small), 20 random stocks per bucket with seed 42. Result: `data/reference/universe.csv`.

## Rebuild from scratch
```bash
python -m data.nse_download --start 2021-12-01 --end 2026-11-30   # ~40 min, polite 1.5 s delay
python -m data.build
python -m data.second_source                                      # needs internet + yfinance
```
Daily: `python -m data.update_today`.

## Known problems / decisions (keep this honest)
- Dividends are NOT adjusted. Demergers and rights issues are NOT adjusted (see corporate_actions_review.csv).
- Stocks that move from EQ to BE series disappear from the EQ-only table; they show up as gaps/ends.
- Prices are rescaled by every new split, so each build records its date.

## Finding every inconsistency at once
```bash
python -m data.diagnose              # audits all raw files and the clean table; never changes data
python -m data.diagnose --raw-only   # before the first build
```
Report: `data/logs/diagnosis.md`. It groups problems by CAUSE (corrupt zips, wrong-date files,
unknown headers, partial files, days never downloaded) and lists SUSPECTED UNRECORDED SPLITS with a
candidate `manual_actions.csv` line to confirm against NSE. Fix causes in code or by re-downloading,
never by hand-editing rows.
