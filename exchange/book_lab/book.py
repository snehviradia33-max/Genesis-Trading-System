"""Week 1, Guide 02: an order book and a matching engine (the simple design).

Design in one line: ONE list of waiting orders, kept in the order they arrived, plus a
set of every ID ever seen so nobody can reuse one.

Input  (orders.txt, one line per event, each line arrives after the one above it):
    L <id> <B|S> <price> <shares>     limit order: trade at this price or better
    M <id> <B|S> 0 <shares>           market order: trade now at any price (the 0 is ignored)
    X <id>                            cancel whatever is left of that order
Output (one line per thing that happens):
    REST   id price shares_left       the order now waits in the book
    FILL   incoming resting price n   n shares traded, at the WAITING order's price
    CANCEL id shares_left             a cancel worked
    EXPIRE id shares_left             a market order could not get its last shares
    REJECT id                         bad cancel, or a reused ID. Nothing changed
    OPEN   id side price shares_left  at the end: every order still waiting, in arrival order

Run (in the folder that holds orders.txt):
    python book.py                     prints the events
    python book.py --trace             also shows both sides of the book after every line
    python book.py --state --upto 4    best bid / best ask after the first 4 lines
    python book.py my_orders.txt       read a different file

The two rules (price-time priority): better price first; at the same price, whoever
arrived first. A trade always happens at the WAITING order's price.
"""
from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass


@dataclass
class Order:
    id: str
    side: str       # 'B' (buy) or 'S' (sell)
    price: int
    shares: int     # shares STILL waiting (goes down as the order is filled)
    seq: int        # arrival number: the tie-breaker, and the order of the OPEN list


class BadRow(ValueError):
    """A line of orders.txt that is not a valid L, M or X line."""


# ------------------------------------------------------------------ reading the file
def parse_orders(lines):
    """Turn text lines into tuples. Validates EVERYTHING before anything runs, so a bad
    row means nothing is printed at all (not half an answer)."""
    rows = []
    for number, raw in enumerate(lines, start=1):
        text = raw.strip()
        if not text:
            continue                                   # blank lines are fine
        parts = text.split()
        try:
            kind = parts[0]
            if kind in ("L", "M") and len(parts) == 5 and parts[2] in ("B", "S"):
                price, shares = int(parts[3]), int(parts[4])
                if shares <= 0 or (kind == "L" and price <= 0):
                    raise ValueError
                rows.append((kind, parts[1], parts[2], price, shares))
            elif kind == "X" and len(parts) == 2:
                rows.append(("X", parts[1]))
            else:
                raise ValueError
        except ValueError:
            raise BadRow(f"Bad row on line {number}: {text}") from None
    return rows


# ------------------------------------------------------------------ the book
class Book:
    def __init__(self, check=False):
        self.waiting: list[Order] = []     # resting orders, oldest first
        self.seen: set[str] = set()        # every ID ever used, even if filled or cancelled
        self.arrivals = 0
        self.traded = 0                    # total shares traded so far
        self.check = check                 # True = verify the invariants after every line

    # ---- looking at the book
    def best_bid(self):
        prices = [o.price for o in self.waiting if o.side == "B"]
        return max(prices) if prices else None

    def best_ask(self):
        prices = [o.price for o in self.waiting if o.side == "S"]
        return min(prices) if prices else None

    def ladder(self, side):
        """[(id, shares), ...] best first: highest bid / lowest ask, earliest first on ties."""
        orders = [o for o in self.waiting if o.side == side]
        orders.sort(key=lambda o: (-o.price if side == "B" else o.price, o.seq))
        return [(o.id, o.shares) for o in orders]

    def _best_opposite(self, side):
        """The best waiting order on the OTHER side, or None.
        Tie rule: only replace the current pick when the new one is STRICTLY better.
        Waiting orders are scanned oldest first, so on equal prices the oldest keeps winning."""
        best = None
        for o in self.waiting:
            if o.side == side:
                continue
            if best is None:
                best = o
            elif side == "B" and o.price < best.price:      # buyer wants the CHEAPEST seller
                best = o
            elif side == "S" and o.price > best.price:      # seller wants the HIGHEST buyer
                best = o
        return best

    # ---- events
    def new_order(self, kind, oid, side, price, shares):
        if oid in self.seen:
            return [f"REJECT {oid}"]                         # an ID can never be reused
        self.seen.add(oid)
        self.arrivals += 1
        out, remaining = [], shares
        while remaining > 0:
            best = self._best_opposite(side)
            if best is None:
                break                                        # nobody on the other side
            if kind == "L":                                  # a limit is a boundary
                if side == "B" and best.price > price:
                    break
                if side == "S" and best.price < price:
                    break
            size = min(remaining, best.shares)
            out.append(f"FILL {oid} {best.id} {best.price} {size}")   # the WAITING order's price
            remaining -= size
            best.shares -= size
            self.traded += size
            if best.shares == 0:
                self.waiting.remove(best)                    # fully filled: leaves the book
        if remaining > 0:
            if kind == "L":                                  # a limit order waits for the rest
                self.waiting.append(Order(oid, side, price, remaining, self.arrivals))
                out.append(f"REST {oid} {price} {remaining}")
            else:                                            # a market order never waits
                out.append(f"EXPIRE {oid} {remaining}")
        return out

    def cancel(self, oid):
        for o in self.waiting:
            if o.id == oid:
                self.waiting.remove(o)
                return [f"CANCEL {oid} {o.shares}"]
        return [f"REJECT {oid}"]            # unknown, already filled, or already cancelled

    def process(self, row):
        out = self.cancel(row[1]) if row[0] == "X" else self.new_order(*row)
        if self.check:
            self.check_invariants()
        return out

    def open_lines(self):
        return [f"OPEN {o.id} {o.side} {o.price} {o.shares}" for o in self.waiting]

    def check_invariants(self):
        """The four things that must be true after every line (guide, section 9)."""
        ids = [o.id for o in self.waiting]
        assert len(ids) == len(set(ids)), "an ID appears twice in the book"
        assert all(o.shares > 0 for o in self.waiting), "a waiting order has 0 shares"
        bid, ask = self.best_bid(), self.best_ask()
        assert bid is None or ask is None or bid < ask, "best bid is not below best ask"
        # 4th rule (every fill takes the same shares off both sides) holds by construction:
        # a FILL line carries ONE size and is applied to both orders.


# ------------------------------------------------------------------ helpers for the CLI
def fmt_side(pairs):
    return ", ".join(f"{i}:{n}" for i, n in pairs) if pairs else "-"


def describe_state(book):
    bid, ask = book.best_bid(), book.best_ask()
    lines = [f"best bid: {bid if bid is not None else '-'}   best ask: {ask if ask is not None else '-'}"]
    if bid is not None and ask is not None:
        lines.append(f"spread: {ask - bid}   mid: {(ask + bid) / 2:g}")
    else:
        lines.append("one side is empty: no spread, no mid")
    for side, name in (("S", "asks"), ("B", "bids")):
        levels = {}
        for o in book.waiting:
            if o.side == side:
                levels.setdefault(o.price, []).append(o)
        for price in sorted(levels, reverse=(side == "B")):
            os_ = levels[price]
            lines.append(f"  {name} @ {price}: {sum(o.shares for o in os_)} shares "
                         f"({', '.join(f'{o.id}:{o.shares}' for o in os_)})")
    return lines


def run_file(path, trace=False, upto=None, check=False):
    """Run an orders file. Returns (output_lines, book). Raises BadRow / OSError."""
    with open(path, encoding="utf-8-sig") as f:
        rows = parse_orders(f.read().splitlines())
    if upto is not None:
        rows = rows[:upto]
    book, out = Book(check=check), []
    for n, row in enumerate(rows, start=1):
        out += book.process(row)
        if trace:
            out.append(f"# line {n}: bids {fmt_side(book.ladder('B'))} | "
                       f"asks {fmt_side(book.ladder('S'))} | traded so far {book.traded}")
    out += book.open_lines()
    return out, book


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("orders", nargs="?", default="orders.txt")
    ap.add_argument("--trace", action="store_true", help="show the book after every line")
    ap.add_argument("--state", action="store_true", help="show best bid / ask and depth at the end")
    ap.add_argument("--upto", type=int, help="only use the first N lines")
    ap.add_argument("--check", action="store_true", help="verify the invariants after every line")
    a = ap.parse_args(argv)
    try:
        out, book = run_file(a.orders, a.trace, a.upto, a.check)
    except FileNotFoundError:
        print(f"Missing {a.orders}", file=sys.stderr)
        return 1
    except (BadRow, OSError) as exc:
        print(exc, file=sys.stderr)
        return 1
    if out:
        print("\n".join(out))
    if a.state:
        print("\n".join(describe_state(book)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
