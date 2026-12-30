# Portfolio Backtesting Lab

A multi-stock backtester that simulates trading using a shared cash balance. It tracks holdings, transaction fees, slippage, cash and daily equity.

## Ownership

| Role | GitHub |
|---|---|
| Builder | @SnehaChoraria |
| Validator | @snehviradia33-max |

## How It Works

Prices → Strategy weights → Target shares → Trades → Cash and holdings → Closing equity

- Decisions are made after the market closes.
- Trades execute at the next day's open.
- Target quantities are rounded down to whole shares.
- Sells execute before buys.
- Buys are limited by available cash, including fees.
- Stocks are processed alphabetically for deterministic execution.

## File Structure

| File or folder | Purpose |
|---|---|
| `engine.py` | Multi-stock backtesting engine |
| `prices.csv` | Daily stock prices |
| `weights.csv` | Manual allocation decisions |
| `hold.csv` | Buy-and-hold decisions |
| `cross.csv` | Moving-average crossover decisions |
| `strategy` | Generates strategy weights |
| `worksheet.csv` | Manually calculated daily balances and trades |
| `verify.py` | Checks engine output against expected results |
| `tests/` | Test inputs, rates and expected outputs |
| `expected/` | Expected outputs for the main examples |
| `reference/` | Reference implementations |
| `DESIGN.md` | Engine design decisions |
| `VALIDATION.md` | Independent validator's findings |
| `*_run.txt` | Saved backtest outputs |

## Input Formats

### Prices

`date,ticker,open,high,low,close,volume`

### Weights

`date,ticker,target_weight`

A weight of `0.4` means a target allocation of 40%. A decision date must include every stock. Dates without decisions retain existing holdings.

## Run the Engine

Open a terminal inside `backtester/portfolio_lab/`.

```bash
python3 engine.py prices.csv weights.csv 0.001 0
```

Arguments:

- `prices.csv` — price data
- `weights.csv` — strategy decisions
- `0.001` — fee rate of 0.1%
- `0` — slippage rate

## Run the Scenarios

```bash
python3 engine.py prices.csv weights.csv 0.001 0 > base_run.txt
python3 engine.py prices.csv hold.csv 0.001 0 > hold_run.txt
python3 engine.py prices.csv cross.csv 0.001 0 > cross_run.txt
python3 engine.py prices.csv weights.csv 0.001 0.002 > stress_run.txt
```

## Expected Results

| Scenario | Final equity |
|---|---:|
| Base | ₹1,063.9300 |
| Buy and hold | ₹1,007.2000 |
| Moving-average crossover | ₹930.8490 |
| Stress | ₹1,059.7901 |

Check the final lines with

```bash
tail -n 1 base_run.txt hold_run.txt cross_run.txt stress_run.txt
```

## Generate Strategy Weights

```bash
python3 strategy --data prices.csv --out /tmp/hold_weights.csv --mode hold
python3 strategy --data prices.csv --out /tmp/cross_weights.csv --mode cross
```

- **Hold** keeps the initial allocation.
- **Cross** compares the two-day and three-day moving averages.

Run the generated crossover weights

```bash
python3 engine.py prices.csv /tmp/cross_weights.csv 0.001 0
```

## Run Tests

```bash
python3 verify.py python3 engine.py
```

Expected output

```text
All checks passed.
```

The checks cover accounting, cash limits, fees, slippage, shuffled inputs, invalid data and look-ahead bias.

## Output Format

```text
FILL date ticker shares price fee
DAY date cash equity
```

Negative share quantities represent sales.

## Limitations

The lab uses whole shares and a complete daily price grid. It excludes corporate actions, borrowing, order-book depth and volume limits.

The portfolio engine follows the lab rules. The Horizon backtester uses its separate contract.

## Validation

See `VALIDATION.md` for the independent review and sign-off.