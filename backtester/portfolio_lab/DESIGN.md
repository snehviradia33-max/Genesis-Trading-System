# Portfolio Backtester Design

## Ownership
- Builder: @SnehaChoraria
- Validator: @snehviradia33-max

## Data Flow
Prices → Weights → Target shares → Trades → Cash → Equity

## State
Track cash, shares held per stock, and pending targets.

## Position Sizing
Calculate target shares using closing equity and closing prices.
Round down to whole shares.

## Trade Execution
Execute decisions at the next trading day's open.
Sell first, then buy in alphabetical ticker order.

## Costs
Apply slippage to execution prices and charge fees on every trade.

## Cash Limits
Reduce buy quantities when cash is insufficient.
Never allow negative cash.

## Missing Data
Reject duplicate or missing price rows in the lab.

## Final Day
Calculate closing equity. Do not execute the final day's decisions.