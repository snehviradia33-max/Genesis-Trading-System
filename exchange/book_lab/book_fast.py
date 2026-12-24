"""The FASTER design from section 7 of the guide, used to cross-check book.py.

Not your hand-in. It exists for one reason: two engines written in different ways should
give identical output on thousands of random order streams. If they ever differ, one of
them has a bug. (This is called differential testing.)

How it differs from book.py (the simple design: one list, scan everything):
  * one first-come-first-served queue (a deque) PER PRICE;
  * a heap of prices, so the best price is found without looking at every order;
  * a dict from ID to order, so a cancel finds its order at once.

The guide's question: how do you remove an order from the MIDDLE of a queue without
changing anyone else's place? Here the answer is LAZY DELETION: a cancelled order is just
marked dead (live = False) and left where it is. The matching loop throws away dead orders
when they reach the front of their queue. Nobody else moves.

Cost: finding the best price is O(log n) instead of O(n), a cancel is O(1), a fill is O(1).

    python book_fast.py [orders.txt]      (same input and output as book.py)
"""
from __future__ import annotations

import heapq
import sys
from collections import deque
from dataclasses import dataclass

from book import BadRow, parse_orders


@dataclass
class FOrder:
    id: str
    side: str
    price: int
    shares: int
    seq: int
    live: bool = True


class FastBook:
    def __init__(self):
        self.levels = {"B": {}, "S": {}}      # side -> {price: deque of orders, oldest first}
        self.heaps = {"B": [], "S": []}       # prices; bids stored negated so the heap top is the highest
        self.live = {}                        # id -> order, only orders that are waiting
        self.seen = set()
        self.seq = 0

    def _best_level(self, side):
        """(price, queue) of the best price on `side`, with a live order at the front; or None."""
        heap, levels = self.heaps[side], self.levels[side]
        while heap:
            price = -heap[0] if side == "B" else heap[0]
            queue = levels.get(price)
            while queue and not queue[0].live:      # lazy deletion: drop cancelled/filled fronts
                queue.popleft()
            if queue:
                return price, queue
            levels.pop(price, None)                 # level is empty: forget it
            heapq.heappop(heap)
        return None

    def new_order(self, kind, oid, side, price, shares):
        if oid in self.seen:
            return [f"REJECT {oid}"]
        self.seen.add(oid)
        self.seq += 1
        out, remaining = [], shares
        opposite = "S" if side == "B" else "B"
        while remaining > 0:
            level = self._best_level(opposite)
            if level is None:
                break
            best_price, queue = level
            if kind == "L":
                if side == "B" and best_price > price:
                    break
                if side == "S" and best_price < price:
                    break
            head = queue[0]
            size = min(remaining, head.shares)
            out.append(f"FILL {oid} {head.id} {head.price} {size}")
            remaining -= size
            head.shares -= size
            if head.shares == 0:
                head.live = False
                queue.popleft()
                del self.live[head.id]
        if remaining > 0:
            if kind == "L":
                order = FOrder(oid, side, price, remaining, self.seq)
                levels = self.levels[side]
                if price not in levels:
                    levels[price] = deque()
                    heapq.heappush(self.heaps[side], -price if side == "B" else price)
                levels[price].append(order)
                self.live[oid] = order
                out.append(f"REST {oid} {price} {remaining}")
            else:
                out.append(f"EXPIRE {oid} {remaining}")
        return out

    def cancel(self, oid):
        order = self.live.pop(oid, None)
        if order is None:
            return [f"REJECT {oid}"]
        order.live = False                          # stays in its queue, nobody else moves
        return [f"CANCEL {oid} {order.shares}"]

    def process(self, row):
        return self.cancel(row[1]) if row[0] == "X" else self.new_order(*row)

    def open_lines(self):
        return [f"OPEN {o.id} {o.side} {o.price} {o.shares}"
                for o in sorted(self.live.values(), key=lambda o: o.seq)]


def run_lines(lines):
    book, out = FastBook(), []
    for row in parse_orders(lines):
        out += book.process(row)
    return out + book.open_lines()


def main(argv=None):
    path = (argv or sys.argv[1:] or ["orders.txt"])[0]
    try:
        with open(path, encoding="utf-8-sig") as f:
            out = run_lines(f.read().splitlines())
    except FileNotFoundError:
        print(f"Missing {path}", file=sys.stderr)
        return 1
    except BadRow as exc:
        print(exc, file=sys.stderr)
        return 1
    if out:
        print("\n".join(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
