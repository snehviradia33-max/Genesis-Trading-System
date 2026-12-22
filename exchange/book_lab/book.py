
from __future__ import annotations

import argparse
import sys
from dataclasses import dataclass


@dataclass
class Order:
    id: str
    side: str   
    price: int
    shares: int     
    seq: int    


class BadRow(ValueError):
    """A line of orders.txt that is not a valid L, M or X line."""


# reading the file
def parse_orders(lines):
    rows = []
    for number, raw in enumerate(lines, start=1):
        text = raw.strip()
        if not text:
            continue                              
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


# the book
class Book:
    def __init__(self, check=False):
        self.waiting: list[Order] = []   
        self.seen: set[str] = set()       
        self.arrivals = 0
        self.traded = 0                  
        self.check = check                 

    # ---- looking at the book
    def best_bid(self):
        prices = [o.price for o in self.waiting if o.side == "B"]
        return max(prices) if prices else None

    def best_ask(self):
        prices = [o.price for o in self.waiting if o.side == "S"]
        return min(prices) if prices else None

    def ladder(self, side):
        orders = [o for o in self.waiting if o.side == side]
        orders.sort(key=lambda o: (-o.price if side == "B" else o.price, o.seq))
        return [(o.id, o.shares) for o in orders]

    def _best_opposite(self, side):
        best = None
        for o in self.waiting:
            if o.side == side:
                continue
            if best is None:
                best = o
            elif side == "B" and o.price < best.price:    
                best = o
            elif side == "S" and o.price > best.price:    
                best = o
        return best

    # ---- events
    def new_order(self, kind, oid, side, price, shares):
        if oid in self.seen:
            return [f"REJECT {oid}"]                       
        self.seen.add(oid)
        self.arrivals += 1
        out, remaining = [], shares
        while remaining > 0:
            best = self._best_opposite(side)
            if best is None:
                break                                     
            if kind == "L":                             
                if side == "B" and best.price > price:
                    break
                if side == "S" and best.price < price:
                    break
            size = min(remaining, best.shares)
            out.append(f"FILL {oid} {best.id} {best.price} {size}")   
            best.shares -= size
            self.traded += size
            if best.shares == 0:
                self.waiting.remove(best)                   
        if remaining > 0:
            if kind == "L":                                
                self.waiting.append(Order(oid, side, price, remaining, self.arrivals))
                out.append(f"REST {oid} {price} {remaining}")
            else:                                         
                out.append(f"EXPIRE {oid} {remaining}")
        return out

    def cancel(self, oid):
        for o in self.waiting:
            if o.id == oid:
                self.waiting.remove(o)
                return [f"CANCEL {oid} {o.shares}"]
        return [f"REJECT {oid}"]           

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


#  helpers for the CLI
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
