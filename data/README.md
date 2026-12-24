# Data: NSE Daily Price Pipeline

## Outputs

`data/clean/prices.csv` contains the standard columns:

```text
date,ticker,open,high,low,close,volume
```

Prices are adjusted for splits and bonuses, but not dividends.  
`data/clean/prices_clean.parquet` also contains raw prices and `adj_factor`.  
`data/clean/build_info.json` records build details.

## Sources

- **Prices:** NSE daily bhavcopy files in `data/raw/bhavcopy/`. Download dates are not recorded.
- **Corporate actions:** Source links and review notes are in [`data/reference/corporate_actions_sources.md`](reference/corporate_actions_sources.md). Manual adjustments are listed in [`data/reference/manual_actions.csv`](reference/manual_actions.csv). Source download dates are not recorded.
- **Second-source comparison:** Yahoo Finance through `yfinance`, using `.NS` tickers.

## Universe

The universe was selected using the first 12 months of the data window so later-delisted stocks could be included. Stocks needed data for at least 90% of those days and an average daily traded value of at least Rs 50 lakh. The stocks were split into large-, mid-, and small-cap buckets, then 20 were randomly selected from each bucket using seed 42.

The result is recorded in `data/reference/universe.csv`.
For data-pipeline validation and sign-off, see [../VALIDATION.md](../VALIDATION.md).

## Rebuild the dataset

The download takes about 40 minutes and uses a 1.5-second delay between requests.

```bash
python -m data.nse_download --start 2021-12-01 --end 2026-11-30
python -m data.build
python -m data.second_source
```

The second-source comparison needs internet access and `yfinance`.

To update today’s data, run:

```bash
python -m data.update_today
```

## Known limitations and decisions

- Dividends are not adjusted.
- Demergers and rights issues are not adjusted; see `corporate_actions_review.csv`.
- The parser keeps both EQ and BE series. BE trades have trade-for-trade restrictions.
- Prices are rescaled by each new split. Each build records its build date.

## Diagnose data issues

```bash
python -m data.diagnose
python -m data.diagnose --raw-only
```

Use `--raw-only` before the first build. Diagnosis reports are saved to `data/logs/diagnosis.md`. The report groups problems such as corrupt ZIPs, wrong-date files, unknown headers, partial files, and missing trading days. It also lists suspected unrecorded splits with candidate entries for `manual_actions.csv`.

Fix the underlying cause in code or by re-downloading data. Do not hand-edit price rows.

