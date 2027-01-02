# Genesis Trading System

**Team OddlySpecific · Genesis 2.0 Fintech track**

This project brings together an NSE price-data pipeline, a backtester, an exchange matching engine, and trading bots.

## Components

| Component | Purpose | Guide |
|---|---|---|
| `data/` | Download, clean, and validate NSE price data | [`data/README.md`](data/README.md) |
| `backtester/` | Week 1 backtesting labs and later backtester work | [`backtester/README.md`](backtester/README.md) |
| `exchange/` | TCP exchange server and matching engine | [`exchange/README.md`](exchange/README.md) |
| `bots/` | Market-making bot | [`bots/README.md`](bots/README.md) |
| `research/` | Strategy research and notes | `research/` |

## Team and review

| Component | Builder | Validator |
|---|---|---|
| `data/` | @snehviradia33-max | @SnehaChoraria |
| `backtester/` | @snehviradia33-max | @SnehaChoraria |
| `research/` | @SnehaChoraria | @snehviradia33-max |
| `exchange/` | @SnehaChoraria | @snehviradia33-max |
| `bots/` | @SnehaChoraria | @snehviradia33-max |

Changes go through pull requests and require approval from the component’s validator. Validation records are collected in [`VALIDATION.md`](VALIDATION.md).

## Get started

From the repository root, create a Python environment and install the requirements.

macOS or Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r data/requirements.txt
python -m pytest -q
```

Windows PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r data/requirements.txt
python -m pytest -q
```

The C++ order-book tests run when a C++17 compiler such as `g++` is available.

## Run a component

- For data downloads, builds, and diagnostics, follow [`data/README.md`](data/README.md).
- For the practice and own-data backtesting labs, follow [`backtester/README.md`](backtester/README.md).
- For the exchange server, client examples and lab checks, follow [`exchange/README.md`](exchange/README.md).
- For the market-making bot, see [`bots/README.md`](bots/README.md).
