# Backtesting lab — five-day example

This folder contains a five-day backtesting exercise in Python and C++17.

| | |
|---|---|
| Program author | @snehviradia33-max |
| Validator | @SnehaChoraria |
| Languages | Python 3 (`run.py`) and C++17 (`run.cpp`) |
| Practice data | Fixed example in `lab_prices.csv` |
| Own-data exercise | Generated in `../lab_own`; details are recorded in `../lab_own/rule.json` |

Validation results for the practice lab and own-data lab are recorded in [../VALIDATION.md](../VALIDATION.md).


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

The current own-data run is in `../lab_own`. Its ticker, dates, run command, and results are documented in [`../lab_own/README.md`](../lab_own/README.md).


## What is in this folder

| File | Purpose |
|---|---|
| `lab_prices.csv`, `expected.txt` | Five practice days and their expected output |
| `run.py`, `run.cpp` | Python and C++17 backtester implementations |
| `break_tests.py` | Validator checks A–I and additional cases |
| `backtest101.py` | Companion exercise for the Backtesting 101 reading |
| `make_own_lab.py`, `own_report.py` | Generate an own-data exercise and summarize its results |
| `VALIDATION.md` | Validator’s record of the backtester checks |

For the current own-data dataset, its run command, parameters, and results, see [`../lab_own/README.md`](../lab_own/README.md).

## Limits

The five-day exercise checks arithmetic and basic trade handling. It does not show whether a strategy is profitable. The model assumes each order fills fully at the open, charges a 0.1% fee per side, has no slippage, and earns no interest on spare cash.