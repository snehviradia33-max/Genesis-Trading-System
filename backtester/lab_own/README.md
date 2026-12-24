# Five-day own-data backtest

This folder contains a five-day backtest using ADVANIHOTR data. It checks the backtester’s arithmetic for one buy and one sell; it does not test whether a strategy is profitable.

| | |
|---|---|
| Program author | @snehviradia33-max |
| Validator | @SnehaChoraria |
| Languages | Python 3 (`run.py`) and C++17 (`run.cpp`) |
| Practice data | The fixed five-day example in `lab_prices.csv` |
| Own-data example | Generated in `../lab_own`; source and run parameters are recorded in `../lab_own/rule.json` |
| Ticker | `ADVANIHOTR` |

Validation results for the practice lab and own-data lab are recorded in [../VALIDATION.md](../VALIDATION.md).

For the general practice instructions and test commands, see [`../lab/README.md`](../lab/README.md).

## Run this dataset

Run the Python version from this folder:

```bash
python3 run.py --prices lab_prices.csv --cash 1000 --buy-day 2 --sell-day 4 --shares 10 --fee 0.001 > actual.txt
cat actual.txt
```
The selected ticker, dates, and rule settings are recorded in `lab_own/rule.json`.

## What is in this folder

| File | Purpose |
|---|---|
| `lab_prices.csv` | Five own-data dates with open and close prices |
| `rule.json` | Ticker, dates, starting cash, trade settings, and source |
| `run.py`, `run.cpp` | Python and C++17 backtest programs |
| `actual.txt` | Output from the latest run |
| `VALIDATION.md` | Validation record for this own-data run |


## Three lines on my own five days (dates and numbers)

From `backtester/lab_own`, run `python3 ../lab/own_report.py --dir .` 

1. Biggest stock move: -4.39% on 2024-06-04 (close 68.35 -> 65.35).
2. Biggest account change: -3.04% (-30.00) on 2024-06-04: 10 shares held overnight moved -30.00.
3. Total fees: 1.36 (the price gain before fees was -41.49, so fees took 3% of it).

