import argparse
import json
import socket
import socketserver
import threading


def integer(value):
    return type(value) is int


class Exchange:
    def __init__(self):
        self.lock = threading.RLock()
        self.clients = set()
        self.tick = 1
        self.clear()

    def clear(self):
        self.orders = {}
        self.used = {}
        self.next_id = 1
        self.trade_id = 0
        self.seq = 0
        self.last = None

    def send(self, client, message):
        try:
            client.request.sendall((json.dumps(message, separators=(",", ":")) + "\n").encode())
        except OSError:
            self.clients.discard(client)

    def update(self):
        def levels(side):
            totals = {}
            for o in self.orders.values():
                if o["status"] == "open" and o["side"] == side:
                    p = o["price"]
                    totals[p] = totals.get(p, 0) + o["remaining"]
            return [[p, totals[p]] for p in sorted(totals, reverse=side == "buy")[:5]]
        msg = dict(type="book_update", seq=self.seq, bids=levels("buy"),
                   asks=levels("sell"), last_trade=self.last)
        for client in list(self.clients):
            self.send(client, msg)

    def process(self, client, raw):
        with self.lock:
            try:
                if len(raw) > 4096 or not raw.endswith(b"\n") or raw.startswith(b"\xef\xbb\xbf"):
                    raise ValueError()
                m = json.loads(raw.decode("utf-8"), parse_constant=lambda _: (_ for _ in ()).throw(ValueError()))
                if not isinstance(m, dict):
                    raise ValueError()
                kind = m.get("type")
                if kind == "reset":
                    if "tick" in m and (not integer(m["tick"]) or m["tick"] not in (1, 5, 10)):
                        raise ValueError()
                    self.tick = m.get("tick", self.tick)
                    self.clear()
                    self.update()
                    return
                if kind == "new_order":
                    cid = m.get("client_id")
                    ot = m.get("order_type", "limit")
                    if not isinstance(cid, str) or not 1 <= len(cid) <= 32 or ot not in ("limit", "market"):
                        raise ValueError()
                    self.new_order(client, m, cid, ot)
                elif kind == "cancel":
                    if not integer(m.get("order_id")):
                        raise ValueError()
                    self.cancel(client, m["order_id"])
                else:
                    raise ValueError()
            except (ValueError, UnicodeError, RecursionError):
                self.send(client, {"type": "error", "reason": "malformed"})
            self.seq += 1
            self.update()

    def new_order(self, client, m, cid, ot):
        side, qty, price = m.get("side"), m.get("qty"), m.get("price")
        used = self.used.setdefault(client, set())
        duplicate = cid in used
        used.add(cid)
        reason = None
        if side not in ("buy", "sell"):
            reason = "bad_side"
        elif not integer(qty) or qty < 1:
            reason = "bad_qty"
        elif ot == "limit" and (not integer(price) or price <= 0):
            reason = "bad_price"
        elif ot == "limit" and price % self.tick:
            reason = "off_tick"
        elif duplicate:
            reason = "duplicate_client_id"
        if reason:
            self.send(client, dict(type="ack", **{"for": "new_order"}, client_id=cid,
                                   status="rejected", reason=reason))
            return
        oid = self.next_id
        self.next_id += 1
        incoming = dict(owner=client, side=side, price=price, remaining=qty, status="open")
        self.orders[oid] = incoming
        self.send(client, dict(type="ack", **{"for": "new_order"}, client_id=cid,
                               order_id=oid, status="accepted"))
        while incoming["remaining"]:
            candidates = [(i, o) for i, o in self.orders.items()
                          if o["status"] == "open" and o["side"] != side]
            if not candidates:
                break
            rid, resting = min(candidates, key=lambda x: (
                x[1]["price"] if side == "buy" else -x[1]["price"], x[0]))
            rp = resting["price"]
            if ot == "limit" and ((side == "buy" and rp > price) or
                                  (side == "sell" and rp < price)):
                break
            n = min(incoming["remaining"], resting["remaining"])
            incoming["remaining"] -= n
            resting["remaining"] -= n
            if not resting["remaining"]:
                resting["status"] = "filled"
            self.trade_id += 1
            self.last = rp
            for i, o in ((oid, incoming), (rid, resting)):
                self.send(o["owner"], dict(type="fill", order_id=i, trade_id=self.trade_id,
                                          side=o["side"], price=rp, qty=n,
                                          remaining=o["remaining"]))
        if not incoming["remaining"]:
            incoming["status"] = "filled"
        elif ot == "market":
            incoming["status"] = "cancelled"
            self.send(client, dict(type="cancelled", order_id=oid,
                                   remaining=incoming["remaining"], reason="market_unfilled"))

    def cancel(self, client, oid):
        o = self.orders.get(oid)
        reason = ("unknown_order" if o is None else
                  "already_filled" if o["status"] == "filled" else
                  "already_cancelled" if o["status"] == "cancelled" else
                  "not_owner" if o["owner"] is not client else None)
        if reason:
            self.send(client, dict(type="ack", **{"for": "cancel"}, order_id=oid,
                                   status="rejected", reason=reason))
        else:
            o["status"] = "cancelled"
            self.send(client, dict(type="ack", **{"for": "cancel"}, order_id=oid,
                                   status="cancelled", remaining=o["remaining"]))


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
