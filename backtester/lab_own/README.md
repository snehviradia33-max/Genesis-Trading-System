# Five-day own-data backtest

This folder contains a five-day backtest using ADVANIHOTR data. It checks the backtester’s arithmetic for one buy and one sell; it does not test whether a strategy is profitable.

| | |
|---|---|
| Program author | @snehviradia33-max |
| Validator | @SnehaChoraria |
| Languages | Python 3 (`run.py`) and C++17 (`run.cpp`) |
| Practice data | The fixed five-day example in `lab_prices.csv` |
| Own-data example | Generated in `../lab_own`; source and run parameters are recorded in `../lab_own/rule.json` |

Validation results are recorded in `VALIDATION.md`.

## Exact run commands

Run these commands from this folder.

## Exact run commands

Run these commands from this folder.

Python practice file:

```bash
python3 run.py > actual.txt
diff -u expected.txt actual.txt
```

Windows PowerShell:

```powershell
py -3 run.py > actual.txt
Compare-Object (Get-Content expected.txt) (Get-Content actual.txt)
```

C++17 practice file:

```bash
g++ -std=c++17 run.cpp -o demo
./demo > actual.txt
diff -u expected.txt actual.txt
```

Windows PowerShell, if a C++17 compiler is installed:

```powershell
g++ -std=c++17 run.cpp -o demo.exe
.\demo.exe > actual.txt
Compare-Object (Get-Content expected.txt) (Get-Content actual.txt)
```

## Own five days

Generate an own-data exercise from a ticker in the project universe:

```bash
python3 make_own_lab.py --ticker RELIANCE
```

The generated files go into `../lab_own`. Run the current ADVANIHOTR example from that folder with:

```bash
cd ../lab_own
python3 run.py --prices lab_prices.csv --cash 1000 --buy-day 2 --sell-day 4 --shares 10 --fee 0.001 > actual.txt
```

The selected ticker, dates, and rule settings are recorded in `lab_own/rule.json`. Results for the current own-data example are documented in [`../lab_own/README.md`](../lab_own/README.md).

## What is in this folder


| File | Purpose |
|---|---|
| `lab_prices.csv`, `expected.txt` | Five practice days and their expected output |
| `run.py`, `run.cpp` | Python and C++17 backtester implementations |
| `break_tests.py` | Python checks A–I for the practice backtester |
| `backtest101.py` | Companion exercise for the Backtesting 101 reading |
| `make_own_lab.py`, `own_report.py` | Generate an own-data exercise and summarize its results |
| `VALIDATION.md` | Validator’s record of the backtester checks |

## Limits

The five-day exercise checks arithmetic and basic trade handling. It does not show whether a strategy is profitable. The model assumes each order fills fully at the open, charges a 0.1% fee per side, has no slippage, and earns no interest on spare cash.

## Three lines on my own five days (dates and numbers)

From `backtester/lab_own`, run `python3 ../lab/own_report.py --dir .` 

1. Biggest stock move: -4.39% on 2024-06-04 (close 68.35 -> 65.35).
2. Biggest account change: -3.04% (-30.00) on 2024-06-04: 10 shares held overnight moved -30.00.
3. Total fees: 1.36 (the price gain before fees was -41.49, so fees took 3% of it).

## Limits

Five days check the arithmetic. They say nothing about whether a strategy makes money.
Assumptions: every order fills fully at the open; fee 0.1% per side; no slippage; spare cash earns nothing.
