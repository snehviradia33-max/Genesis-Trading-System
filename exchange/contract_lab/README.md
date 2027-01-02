# Exchange Contract Lab

This lab covers TCP communication, shared order books and matching between multiple clients. It includes the Week 2 Guide 02 exercises and checks for the Week 1 matching engine.

## Ownership

| Role | GitHub |
|---|---|
| Builder | @SnehaChoraria |
| Validator | @snehviradia33-max |

## Setup

Python 3.10 or newer is required.

Run all commands below from `exchange/contract_lab/`.

## Run the Lab

Start the Python reference engine

```bash
python3 exchange.py
```

The server listens on `127.0.0.1:8765`. Leave it running.

To use the C++ reference engine instead

```bash
g++ -std=c++17 reference/book.cpp -o bookcpp
python3 exchange.py ./bookcpp
```

## Run the Checker

In a second terminal

```bash
python3 verify.py
```

Expected final output

```text
PASS | 9 accepted requests, 6 rejected, 5 trades, final bid 99 x 1
```

Restart the server before each run to clear its order book.

## Manual Exercise

Start a fresh server and open two client terminals.

```bash
python3 client.py
```

Send requests from `manual.jsonl` in this order

| Client | Lines |
|---|---|
| Alice | 1, 2, 3, 6, 9 |
| Bob | 4, 5, 7, 8, 10 |

Wait for the response after each request.

## Week 1 Engine Integration

Start the lab with the existing matching engine

```bash
python3 exchange.py python3 "$PWD/../book_lab/book.py"
```

Run `python3 verify.py` in a second terminal.

The adapter writes the order history to `orders.txt` in a temporary directory and runs the selected engine.

### Engine Input

```text
L id B|S price qty
M id B|S 0 qty
X id
```

### Engine Output

```text
REST id price qty
FILL incoming resting price qty
EXPIRE id qty
CANCEL id qty
REJECT id
OPEN id B|S price qty
```

Debug output must go to stderr.

## Documentation and Evidence

| Document | Purpose |
|---|---|
| [Exchange Design](../DESIGN.md) | Design decisions and matching behaviour |
| [Builder Session](logs/builder_session.md) | Builder's test procedures, results and outstanding checks |
| [VALIDATION.md](VALIDATION.md) | Independent validator's predictions, results and sign-off |
| [worksheet.csv](worksheet.csv) | Predictions for the ten lab actions |
| [expected.txt](expected.txt) | Expected lab response trace |

The builder records their own checks in the session log. The validator independently completes and signs `VALIDATION.md`.

## File Reference

| File | Purpose |
|---|---|
| `exchange.py` | Lab TCP server and engine adapter |
| `client.py` | Interactive JSON client |
| `verify.py` | Automated lab checker |
| `manual.jsonl` | Alice and Bob exercise requests |
| `reference/` | Reference matching engines |

## Known Limits

- The lab uses one simulated stock.
- Book updates show only the best bid and ask.
- Orders remain in the book after a client disconnects.
- The adapter replays the order history for each request.
- The lab uses a simplified protocol.

For the main Contract 2 implementation, see the [Exchange README](../README.md).

Press `Ctrl+C` to stop the server.