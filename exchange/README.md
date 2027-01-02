# Exchange

The exchange accepts orders from TCP clients, matches them against a shared order book and sends Contract 2 replies.

## Ownership

| Role | GitHub |
|---|---|
| Builder | @SnehaChoraria |
| Validator | @snehviradia33-max |

## Structure

| File or folder | Purpose |
|---|---|
| `server.py` | TCP server, protocol handling and connection ownership |
| `book_lab/` | Week 1 matching engine reused by the server |
| `contract_lab/` | Simplified lab protocol, worksheet and checker |

## Run the exchange

From the repository root

```bash
python3 exchange/server.py --port 8765
```

Leave the server running. Open two more terminals and run this in each

```bash
nc 127.0.0.1 8765
```

In Alice's terminal, send these messages one at a time

```json
{"type":"reset","tick":5}
{"type":"new_order","client_id":"a1","side":"sell","price":10000,"qty":5}
```

In Bob's terminal, send

```json
{"type":"new_order","client_id":"b1","side":"buy","price":10005,"qty":3}
```

Both clients should receive fills for 3 shares at 10000 paise and the same book update showing 2 shares remaining on the ask side.

Press `Ctrl+C` in each terminal to stop the clients and server.

## Matching rules

- Better prices trade first. At the same price, the oldest order trades first.
- Trades execute at the resting order's price.
- Partially filled limit orders keep their place.
- Unfilled market quantities are cancelled.
- Only the owning connection can cancel an open order.

## Tests and documentation

- [Exchange design](DESIGN.md) — Architecture and decisions.
- [Contract lab](contract_lab/README.md) — Worksheet, engine adapter and checker.
- [Builder session](contract_lab/logs/builder_session.md) — Commands and recorded results.
- [Lab validation](contract_lab/VALIDATION.md) — Independent lab checks.

From the repository root

```bash
python -m pytest -q
```

The repository tests and simplified lab checker cover different checks from the live Contract 2 socket tests in the builder session.

## Limits

Orders are stored in memory and cleared on restart. Prices use integer paise. Updates show up to five price levels per side. The exchange does not manage account balances or inventory limits.
