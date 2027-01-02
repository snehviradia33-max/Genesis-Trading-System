# Exchange Builder Test Log

## Session details

- Builder: @SnehaChoraria
- Date: 02-01-2027
- Implementation: `exchange/server.py`
- Commit: Pending — tested local working copy
- Protocol: Contract 2

## Earlier in-memory checks

These checks used simulated clients before the Week 1 engine integration. They do not establish full TCP compliance.

## 1. Limit Orders and Partial Fills

### Input

Alice sells 5 units at 10000 paise.
Bob buys 3 units at 10005 paise.

### Expected

- 3 units trade at 10000.
- Alice retains 2 units.
- Bob retains 0 units.
- Both fills share the same trade ID.

### Actual

Alice's fill

```json
{"type":"fill","order_id":1,"trade_id":1,"side":"sell","price":10000,"qty":3,"remaining":2}
```

Bob's responses

```json
{"type":"ack","for":"new_order","client_id":"b1","order_id":2,"status":"accepted"}
{"type":"fill","order_id":2,"trade_id":1,"side":"buy","price":10000,"qty":3,"remaining":0}
{"type":"book_update","seq":2,"bids":[],"asks":[[10000,2]],"last_trade":10000}
```

### Result

PASS — Matching price, quantity, remaining shares and trade ID were correct.

## 2. Cancellation Ownership

### Input

Bob attempts to cancel Alice's order.

```json
{"type":"cancel","order_id":1}
```

### Actual

```json
{"type":"ack","for":"cancel","order_id":1,"status":"rejected","reason":"not_owner"}
{"type":"book_update","seq":3,"bids":[],"asks":[[10000,2]],"last_trade":10000}
```

Alice cancels her own order.

### Actual

```json
{"type":"ack","for":"cancel","order_id":1,"status":"cancelled","remaining":2}
{"type":"book_update","seq":4,"bids":[],"asks":[],"last_trade":10000}
```

### Result

PASS — Foreign cancellation was rejected and the owner removed the remaining quantity.

## 3. Market Order Remainder

### Input

Alice sells 3 units at 10000.
Bob submits a market buy for 5 units.

### Actual — Bob

```json
{"type":"ack","for":"new_order","client_id":"b2","order_id":2,"status":"accepted"}
{"type":"fill","order_id":2,"trade_id":1,"side":"buy","price":10000,"qty":3,"remaining":2}
{"type":"cancelled","order_id":2,"remaining":2,"reason":"market_unfilled"}
{"type":"book_update","seq":2,"bids":[],"asks":[],"last_trade":10000}
```

### Result

PASS — Three units traded and the remaining two were cancelled.

## 4. Malformed JSON

### Input

```text
{broken json}
```

### Actual

```json
{"type":"error","reason":"malformed"}
{"type":"book_update","seq":3,"bids":[],"asks":[],"last_trade":10000}
```

A valid order was processed afterward.

```json
{"type":"ack","for":"new_order","client_id":"valid","order_id":3,"status":"accepted"}
{"type":"book_update","seq":4,"bids":[[10000,2]],"asks":[],"last_trade":10000}
```

### Result

PASS — The in-memory handler recovered and processed the next request.

## 5. Duplicate Client ID

### Input

The same client reused `valid`.

### Actual

```json
{"type":"ack","for":"new_order","client_id":"valid","status":"rejected","reason":"duplicate_client_id"}
{"type":"book_update","seq":5,"bids":[[10000,2]],"asks":[],"last_trade":10000}
```

### Result

PASS — Duplicate ID rejected and book unchanged.

## 6. Tick Size

### Setup

Reset with tick size 5 paise.

### Actual — Invalid price 10002

```json
{"type":"ack","for":"new_order","client_id":"tick-bad","status":"rejected","reason":"off_tick"}
{"type":"book_update","seq":6,"bids":[[10000,2]],"asks":[],"last_trade":10000}
```

### Actual — Valid price 10005

```json
{"type":"ack","for":"new_order","client_id":"tick-good","order_id":4,"status":"accepted"}
{"type":"book_update","seq":7,"bids":[[10005,2],[10000,2]],"asks":[],"last_trade":10000}
```

### Result

PASS — Off-tick price rejected; valid price accepted.

## 7. Invalid Quantity

### Input

Quantity was set to JSON boolean `true`.

### Actual

```json
{"type":"ack","for":"new_order","client_id":"bad","status":"rejected","reason":"bad_qty"}
{"type":"book_update","seq":8,"bids":[[10005,2],[10000,2]],"asks":[],"last_trade":10000}
```

### Result

PASS — Boolean quantity rejected.

## 8. Reset

### Input

```json
{"type":"reset","tick":10}
```

### Actual

```json
{"type":"book_update","seq":0,"bids":[],"asks":[],"last_trade":null}
```

### Result

PASS — Book cleared and sequence reset to zero.

## 9. Tick Size After Reset

### Actual — Price 10005

```json
{"type":"ack","for":"new_order","client_id":"tbad","status":"rejected","reason":"off_tick"}
{"type":"book_update","seq":3,"bids":[],"asks":[],"last_trade":10000}
```

### Actual — Price 10010

```json
{"type":"ack","for":"new_order","client_id":"tgood","order_id":3,"status":"accepted"}
{"type":"book_update","seq":4,"bids":[[10010,1]],"asks":[],"last_trade":10000}
```

### Result

PASS — New tick applied correctly.

## 10. Simulated Disconnect

### Procedure

1. Alice placed a sell order for 3 units at 10000.
2. Alice was removed from the connected-client set.
3. Bob submitted a buy for 3 units at 10000.

### Actual — Bob

```json
{"type":"ack","for":"new_order","client_id":"b3","order_id":2,"status":"accepted"}
{"type":"fill","order_id":2,"trade_id":1,"side":"buy","price":10000,"qty":3,"remaining":0}
{"type":"book_update","seq":2,"bids":[],"asks":[],"last_trade":10000}
```

### Result

PASS — Resting order remained available after simulated disconnection.

Actual socket disconnection still needs testing.

## TCP and lab checks

### Shared book updates

Alice sold 5 shares at 10000 and Bob bought 3 at a limit of 10005. Both received the same final update.

```json
{"type":"book_update","seq":2,"bids":[],"asks":[[10000,2]],"last_trade":10000}
```

Result: PASS.

### Framing checks

The split-write, combined-write and oversized-message checks passed on the earlier server. A valid order was accepted after the oversized message was rejected. Separate writes may be coalesced by TCP.

### Week 1 lab integration

From `exchange/contract_lab`, start the lab adapter

```bash
python3 exchange.py python3 "$PWD/../book_lab/book.py"
```

In another terminal from the same folder, run `python3 verify.py`.

Observed result

```text
PASS | 9 accepted requests, 6 rejected, 5 trades, final bid 99 x 1
```

This checks the simplified lab protocol.

## Post-integration checks

| Check | Result |
|---|---|
| Limit and market matching | PASS |
| Market remainder cancellation | PASS |
| Cancellation ownership | PASS |
| Partial-fill cancellation | PASS |
| Price and time priority | PASS |
| Invalid tick and quantity | PASS |
| Duplicate client ID and rejection priority | PASS |
| Reset and tick persistence | PASS |
| Malformed JSON recovery | PASS |
| Five-level ask display | PASS |

### Price and time priority

Alice received a fill for order 2 (2 shares at 10005) followed by order 3 (2 shares at 10005). Order 1 remained open at 10010.

### Multi-client updates

The observed updates showed five ask levels after six sell orders. The supplied outputs show matching updates, but the four terminal logs were not individually labelled. Confirm each client independently during review.

## Socket evidence

### Price and Time Priority

Alice received these fills in order

```json
{"type":"fill","order_id":2,"trade_id":1,"side":"sell","price":10005,"qty":2,"remaining":0}
{"type":"fill","order_id":3,"trade_id":2,"side":"sell","price":10005,"qty":2,"remaining":1}
{"type":"book_update","seq":4,"bids":[],"asks":[[10005,1],[10010,2]],"last_trade":10005}
```

Result: PASS — Order 2 filled before order 3. Order 1 remained open.

### Cancellation Ownership

Bob received

```json
{"type":"ack","for":"cancel","order_id":1,"status":"rejected","reason":"not_owner"}
```

Alice received after cancelling the remaining shares

```json
{"type":"ack","for":"cancel","order_id":1,"status":"cancelled","remaining":2}
```

Result: PASS — Only the owner could cancel the order.

### Market Remainder

The market buy requested 4 shares. Only 2 were available.

```json
{"type":"cancelled","order_id":3,"remaining":2,"reason":"market_unfilled"}
{"type":"book_update","seq":3,"bids":[],"asks":[],"last_trade":10000}
```

Result: PASS — The remaining 2 shares were cancelled.

### Malformed Input Recovery

```json
{"type":"error","reason":"malformed"}
{"type":"book_update","seq":3,"bids":[[10010,1]],"asks":[],"last_trade":null}
```

A subsequent valid order received an accepted acknowledgement.

Result: PASS — The connection remained usable.

## Repository tests

`python -m pytest -q` reported 103 passed and 4 pandas FutureWarnings in `data/checks.py`. These tests alone do not establish full Contract 2 compliance.

## Socket test commands

The following scripts reproduce the framing and matching checks. They reset the local exchange. Stop other clients first.

Start the exchange from the repository root

```bash
python3 exchange/server.py --port 8765
```

Run the following checks in a second terminal. The matching script uses one connection for both sides.

### 1. Split JSON Message

```bash
python3 - <<'PY'
import socket

with socket.create_connection(("127.0.0.1", 8765), timeout=5) as s:
    f = s.makefile("rb")
    s.sendall(b'{"type":"reset","tick":5}\n')
    print(f.readline().decode().strip())

    s.sendall(b'{"type":"new_order",')
    s.sendall(b'"client_id":"test1","side":"sell","price":10000,"qty":5}\n')

    while True:
        raw = f.readline()
        if not raw:
            raise RuntimeError("Connection closed")
        line = raw.decode().strip()
        print(line)
        if '"book_update"' in line:
            break
PY
```

### 2. Multiple Messages in One Write

```bash
python3 - <<'PY'
import socket

with socket.create_connection(("127.0.0.1", 8765), timeout=5) as s:
    f = s.makefile("rb")
    s.sendall(b'{"type":"reset","tick":5}\n')
    print(f.readline().decode().strip())

    s.sendall(
        b'{"type":"new_order","client_id":"a1","side":"sell","price":10000,"qty":5}\n'
        b'{"type":"new_order","client_id":"b1","side":"buy","price":10005,"qty":3}\n'
    )

    for _ in range(6):
        print(f.readline().decode().strip())
PY
```

### 3. Oversized Message and Recovery

```bash
python3 - <<'PY'
import socket

with socket.create_connection(("127.0.0.1", 8765), timeout=5) as s:
    f = s.makefile("rb")
    s.sendall(b'{"type":"reset"}\n')
    print(f.readline().decode().strip())

    s.sendall(b'x' * 4100 + b'\n')
    for _ in range(2):
        print(f.readline().decode().strip())

    s.sendall(b'{"type":"new_order","client_id":"ok1","side":"buy","price":10000,"qty":1}\n')
    for _ in range(2):
        print(f.readline().decode().strip())
PY
```

### 4. Matching Integration

```bash
python3 - <<'PY'
import socket
import json

with socket.create_connection(("127.0.0.1", 8765), timeout=5) as s:
    f = s.makefile("rb")

    requests = [
        {"type":"reset","tick":5},
        {"type":"new_order","client_id":"a1","side":"sell","price":10000,"qty":5},
        {"type":"new_order","client_id":"b1","side":"buy","price":10005,"qty":3},
        {"type":"new_order","client_id":"b2","side":"buy","order_type":"market","qty":4}
    ]

    for request in requests:
        print("\nSENT:", request)
        s.sendall((json.dumps(request) + "\n").encode())

        while True:
            line = f.readline()
            if not line:
                raise RuntimeError("Connection closed")
            reply = json.loads(line)
            print(reply)
            if reply["type"] == "book_update":
                break
PY
```

## Remaining validation

The recorded checks cover the scenarios above. A real socket disconnect and full independent Contract 2 validation remain to be confirmed. The validator should record their own predictions, results and sign-off.

## Overall builder status

The server now uses the Week 1 `Book` class. The reported post-integration matching and protocol checks passed. Independent validation is pending.
