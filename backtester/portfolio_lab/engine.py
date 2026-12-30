"""Daily multi-stock portfolio backtester."""

import argparse
import csv
import math


def load_rows(path):
    """Read a CSV and organize rows by date and ticker."""
    days = {}

    # utf-8-sig also supports CSV files with a UTF-8 BOM.
    with open(path, encoding="utf-8-sig", newline="") as file:
        for row in csv.DictReader(file):
            day, ticker = row["date"], row["ticker"]
            group = days.setdefault(day, {})

            # Each stock must appear only once per date.
            if ticker in group:
                raise ValueError(f"Duplicate row: {day} {ticker}")

            group[ticker] = row

    return days


def replay(prices, weights, fee, slip):
    """Simulate trades and calculate daily portfolio equity."""

    # Validate rates and input dates.
    if not (0 <= fee < 1 and 0 <= slip < 1):
        raise ValueError("Fee and slippage must be between 0 and 1")

    if not prices:
        raise ValueError("No price rows")

    if not set(weights).issubset(prices):
        raise ValueError("A decision date has no prices")

    # Sort dates chronologically and tickers alphabetically.
    dates = sorted(prices)
    tickers = sorted(prices[dates[0]])

    # Starting account state.
    cash = 1000.0
    held = {ticker: 0 for ticker in tickers}

    # Targets calculated after yesterday's close.
    pending = {}

    for day in dates:
        rows = prices[day]

        # The lab requires one price row per stock per day.
        if set(rows) != set(tickers):
            raise ValueError(f"Missing or unexpected price row on {day}")

        opening = {t: float(rows[t]["open"]) for t in tickers}
        closing = {t: float(rows[t]["close"]) for t in tickers}

        # Reject zero, negative or non-finite prices.
        if not all(math.isfinite(v) and v > 0
                   for v in [*opening.values(), *closing.values()]):
            raise ValueError(f"Invalid price on {day}")

        # Execute sells first (-1), then buys (+1).
        for side in (-1, 1):
            for ticker in tickers:
                if ticker not in pending:
                    continue

                # Positive quantity buys; negative quantity sells.
                quantity = pending[ticker] - held[ticker]

                if quantity * side <= 0:
                    continue

                # Slippage increases buy prices and reduces sell prices.
                price = opening[ticker] * (1 + side * slip)

                if side == 1:
                    # Include the fee when checking affordability.
                    affordable = math.floor(
                        cash / (price * (1 + fee)) + 1e-10
                    )
                    quantity = min(quantity, affordable)

                if quantity == 0:
                    continue

                # Charge fees on the absolute traded value.
                charge = abs(quantity) * price * fee

                # Update cash and the number of shares held.
                cash -= quantity * price + charge
                held[ticker] += quantity

                print(f"FILL {day} {ticker} {quantity} {price:.4f} {charge:.4f}")

        # Value the account using today's closing prices.
        equity = cash + sum(held[t] * closing[t] for t in tickers)
        print(f"DAY {day} {cash:.4f} {equity:.4f}")

        # Clear yesterday's targets before preparing new ones.
        pending = {}

        if day in weights:
            # Every ticker needs a target on a decision date.
            if set(weights[day]) != set(tickers):
                raise ValueError(f"Decision must list every ticker on {day}")

            target = {
                t: float(weights[day][t]["target_weight"])
                for t in tickers
            }

            if any(not math.isfinite(w) or w < 0 for w in target.values()):
                raise ValueError(f"Invalid weight on {day}")

            if sum(target.values()) > 1 + 1e-10:
                raise ValueError(f"Weights exceed 1 on {day}")

            # Calculate whole-share targets for the next open.
            # The tiny tolerance prevents floating-point rounding errors.
            pending = {
                t: math.floor(equity * target[t] / closing[t] + 1e-10)
                for t in tickers
            }


def main():
    """Read terminal arguments and start the simulation."""
    parser = argparse.ArgumentParser()
    parser.add_argument("prices")
    parser.add_argument("weights")
    parser.add_argument("fee", type=float)
    parser.add_argument("slippage", type=float)
    args = parser.parse_args()

    try:
        replay(load_rows(args.prices), load_rows(args.weights),
               args.fee, args.slippage)
    except (ValueError, KeyError, OSError) as error:
        parser.exit(1, f"Error: {error}\n")



if __name__ == "__main__":
    main()