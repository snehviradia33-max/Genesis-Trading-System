# Week 1 lab — the smallest backtester

Fill in the **bold** parts. Nothing below counts until a validator who did not write the
program has signed `VALIDATION.md`.

| | |
|---|---|
| Program written by | **name / GitHub handle** |
| Validated by | **name / GitHub handle** |
| Language(s) | Python (`run.py`) and C++ (`run.cpp`) |
| Data source | **where the five own days came from: NSE bhavcopy, file name, download date, ticker** |

## Exact run commands

Practice file (checks the arithmetic against `expected.txt`):

```
python run.py > actual.txt
# macOS / Linux:  diff actual.txt expected.txt
# Windows:        Compare-Object (Get-Content actual.txt) (Get-Content expected.txt)
```

C++ (same output):

```
g++ -std=c++17 run.cpp -o demo
./demo > actual.txt          # Windows: .\demo.exe > actual.txt
```

My own five days (**fill in the exact command, also saved in rule.json**):

```
python run.py --prices lab_prices.csv --cash **C** --buy-day **2** --sell-day **4** --shares **N** > actual.txt
```

## What is in this folder

| File | What it is |
|---|---|
| `lab_prices.csv`, `expected.txt` | the five practice days and the output the program must print |
| `run.py`, `run.cpp` | the program, in two languages |
| `break_tests.py` | the validator's tests A–E (plus extras); `python break_tests.py` |
| `backtest101.py` | companion for the Backtesting 101 reading: rules, targets, drawdown |
| `make_own_lab.py`, `own_report.py` | build the own-data folder and compute the checks |
| `VALIDATION.md` | the validator's log, signed |

## Three lines on my own five days (dates and numbers)

Paste the output of `python ../lab/own_report.py --dir .` here:

1. Biggest stock move: **…**
2. Biggest account change, and why: **…**
3. Total fees: **…**

## Limits (be honest)

Five days check the arithmetic. They say nothing about whether a strategy makes money.
Assumptions: every order fills fully at the open; fee 0.1% per side; no slippage; spare cash earns nothing.
