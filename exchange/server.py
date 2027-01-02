import argparse
import json
import socket
import socketserver
import threading


def integer(value):
    return type(value) is int

if __package__:
    from .book_lab.book import Book
else:
    from book_lab.book import Book


class Exchange:
    def __init__(self):
        self.lock = threading.RLock()
        self.clients = set()
        self.tick = 1
        self.clear()

    def clear(self):
        self.book = Book(check=True)
        self.orders = {}
        self.used = {}
        self.next_id = 1
        self.trade_id = 0
        self.seq = 0
        self.last = None

    def send(self, client, message):
        try:
            data = json.dumps(message, separators=(",", ":")) + "\n"
            client.request.sendall(data.encode())
        except OSError:
            self.clients.discard(client)

    def update(self):
        def levels(side):
            totals = {}
            for order in self.book.waiting:
                if order.side == side:
                    totals[order.price] = (
                        totals.get(order.price, 0) + order.shares
                    )

            prices = sorted(totals, reverse=(side == "B"))[:5]
            return [[price, totals[price]] for price in prices]

        message = {
            "type": "book_update",
            "seq": self.seq,
            "bids": levels("B"),
            "asks": levels("S"),
            "last_trade": self.last,
        }

        for client in list(self.clients):
            self.send(client, message)

    def process(self, client, raw):
        with self.lock:
            try:
                if (
                    len(raw) > 4096
                    or not raw.endswith(b"\n")
                    or raw.startswith(b"\xef\xbb\xbf")
                ):
                    raise ValueError()

                message = json.loads(
                    raw.decode("utf-8"),
                    parse_constant=lambda _: (
                        _ for _ in ()
                    ).throw(ValueError()),
                )

                if not isinstance(message, dict):
                    raise ValueError()

                kind = message.get("type")

                if kind == "reset":
                    if "tick" in message and (
                        not integer(message["tick"])
                        or message["tick"] not in (1, 5, 10)
                    ):
                        raise ValueError()

                    self.tick = message.get("tick", self.tick)
                    self.clear()
                    self.update()
                    return

                if kind == "new_order":
                    cid = message.get("client_id")
                    order_type = message.get("order_type", "limit")

                    if (
                        not isinstance(cid, str)
                        or not 1 <= len(cid) <= 32
                        or order_type not in ("limit", "market")
                    ):
                        raise ValueError()

                    self.new_order(client, message, cid, order_type)

                elif kind == "cancel":
                    if not integer(message.get("order_id")):
                        raise ValueError()

                    self.cancel(client, message["order_id"])

                else:
                    raise ValueError()

            except (ValueError, UnicodeError, RecursionError):
                self.send(client, {
                    "type": "error",
                    "reason": "malformed",
                })

            self.seq += 1
            self.update()

    def new_order(self, client, message, cid, order_type):
        side = message.get("side")
        qty = message.get("qty")
        price = message.get("price")

        used = self.used.setdefault(client, set())
        duplicate = cid in used
        used.add(cid)

        reason = None

        if side not in ("buy", "sell"):
            reason = "bad_side"
        elif not integer(qty) or qty < 1:
            reason = "bad_qty"
        elif order_type == "limit" and (
            not integer(price) or price <= 0
        ):
            reason = "bad_price"
        elif order_type == "limit" and price % self.tick:
            reason = "off_tick"
        elif duplicate:
            reason = "duplicate_client_id"

        if reason:
            self.send(client, {
                "type": "ack",
                "for": "new_order",
                "client_id": cid,
                "status": "rejected",
                "reason": reason,
            })
            return

        oid = self.next_id
        self.next_id += 1

        self.orders[oid] = {
            "owner": client,
            "side": side,
            "remaining": qty,
            "status": "open",
        }

        # Reuse the Week 1 matching engine.
        kind = "L" if order_type == "limit" else "M"
        book_side = "B" if side == "buy" else "S"
        book_price = price if order_type == "limit" else 0

        events = self.book.new_order(
            kind, str(oid), book_side, book_price, qty
        )

        self.send(client, {
            "type": "ack",
            "for": "new_order",
            "client_id": cid,
            "order_id": oid,
            "status": "accepted",
        })

        for event in events:
            parts = event.split()

            if parts[0] == "FILL":
                incoming_id = int(parts[1])
                resting_id = int(parts[2])
                fill_price = int(parts[3])
                fill_qty = int(parts[4])

                self.trade_id += 1
                self.last = fill_price

                for order_id in (incoming_id, resting_id):
                    order = self.orders[order_id]
                    order["remaining"] -= fill_qty

                    if order["remaining"] == 0:
                        order["status"] = "filled"

                    self.send(order["owner"], {
                        "type": "fill",
                        "order_id": order_id,
                        "trade_id": self.trade_id,
                        "side": order["side"],
                        "price": fill_price,
                        "qty": fill_qty,
                        "remaining": order["remaining"],
                    })

            elif parts[0] == "EXPIRE":
                order = self.orders[oid]
                order["status"] = "cancelled"

                self.send(client, {
                    "type": "cancelled",
                    "order_id": oid,
                    "remaining": order["remaining"],
                    "reason": "market_unfilled",
                })

    def cancel(self, client, oid):
        order = self.orders.get(oid)

        if order is None:
            reason = "unknown_order"
        elif order["status"] == "filled":
            reason = "already_filled"
        elif order["status"] == "cancelled":
            reason = "already_cancelled"
        elif order["owner"] is not client:
            reason = "not_owner"
        else:
            reason = None

        if reason:
            self.send(client, {
                "type": "ack",
                "for": "cancel",
                "order_id": oid,
                "status": "rejected",
                "reason": reason,
            })
            return

        self.book.cancel(str(oid))
        order["status"] = "cancelled"

        self.send(client, {
            "type": "ack",
            "for": "cancel",
            "order_id": oid,
            "status": "cancelled",
            "remaining": order["remaining"],
        })


class Handler(socketserver.StreamRequestHandler):
    def setup(self):
        super().setup()
        self.request.settimeout(None)
        with self.server.book.lock:
            self.server.book.clients.add(self)

    def handle(self):
        try:
            while True:
                line = self.rfile.readline(4097)
                if not line:
                    break
                if len(line) > 4096 and not line.endswith(b"\n"):
                    while True:
                        tail = self.rfile.readline(4097)
                        if not tail or tail.endswith(b"\n"):
                            break
                    line = b""
                self.server.book.process(self, line)
        except (OSError, ConnectionError):
            pass

    def finish(self):
        with self.server.book.lock:
            self.server.book.clients.discard(self)
        super().finish()


class Server(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", required=True, type=int)
    args = parser.parse_args()
    with Server(("0.0.0.0", args.port), Handler) as server:
        server.book = Exchange()
        server.serve_forever()
