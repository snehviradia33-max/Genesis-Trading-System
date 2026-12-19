# Singularity — Team OddlySpecific

A Genesis 2.0 Fintech track project to build an NSE data pipeline, a backtesting engine, an exchange, and trading bots.

## Team and component ownership

| Component | Purpose | Builder | Validator |
|---|---|---|---|
| `data/` | NSE price pipeline | @snehviradia33-max | @SnehaChoraria |
| `backtester/` | Backtesting engine | @snehviradia33-max | @SnehaChoraria |
| `research/` | Strategy research and notes | @SnehaChoraria | @snehviradia33-max |
| `exchange/` | Order book and matching engine (C++) | @SnehaChoraria | @snehviradia33-max |
| `bots/` | Market-making bot | @SnehaChoraria | @snehviradia33-max |

Changes go through pull requests and must be approved by the component’s validator. See [VALIDATION.md](VALIDATION.md) for validation records.

## Quick start

From the repository root, create and activate a Python environment, then install the project requirements and run the tests.

### macOS or Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r data/requirements.txt
python -m pytest
```

### Windows PowerShell

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r data/requirements.txt
python -m pytest
```

## Backtesting lab

The five-day lab checks trade accounting and output. It is a practice exercise, not evidence that a trading strategy is profitable.

From the repository root, run the Python lab:

### macOS or Linux

```bash
cd backtester/lab
python run.py > actual.txt                 # then compare with expected.txt
python break_tests.py                      # the validator's tests A-E (+ extras)
python backtest101.py                      # the numbers from the Backtesting 101 reading
g++ -std=c++17 run.cpp -o demo && ./demo   # same output in C++
```
Own five days: `python make_own_lab.py --ticker <TICKER>` then see `backtester/lab/README.md`.

To diagnose data inconsistencies, run this from the repository root:

```bash
python -m data.diagnose
```
