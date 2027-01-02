# Exchange Design

| Role | GitHub |
|---|---|
| Builder | @SnehaChoraria |
| Validator | @snehviradia33-max |

## 1. Architecture

The exchange consists of a TCP server and an in-memory matching engine.

Clients send JSON messages over TCP. The server reads each message, validates the request, updates the order book and sends the appropriate replies.

```text
Alice ──┐
        ├── TCP Server ── Matching Engine ── Order Book
Bob ────┘                       │
                                └── Replies and book updates
```

## 2. Request Flow

For a new order

1. Read the incoming JSON line.
2. Check that the message follows the protocol.
3. Validate the side, quantity, price and client ID.
4. Assign an order ID if accepted.
5. Match against available orders on the opposite side.
6. Send fills for executed quantities.
7. Keep any remaining limit quantity in the book or cancel the unfilled market quantity.
8. Broadcast the updated book to connected clients.

## 3. Order Book Structure

Orders are stored in memory using their engine-generated order IDs.

Each order tracks its owner, side, price, remaining quantity and status.

Prices are represented as integer paise to avoid floating-point rounding errors.

## 4. Matching Rules

The engine follows price-time priority.

- Buyers match against the lowest available ask first.
- Sellers match against the highest available bid first.
- Orders at the same price are matched in order of arrival.
- Trades execute at the resting order's price.
- Partial fills preserve the resting order's priority.
- Market orders never remain in the book.

## 5. Order IDs and Ownership

The engine assigns an `order_id` to each accepted new order.

The client supplies a `client_id` to identify its request. This ID must be unique within its connection until reset.

Only the connection that owns an open order can cancel it.

## 6. Message Handling

| Message | Purpose | Recipient |
|---|---|---|
| `ack` | Reports acceptance or rejection | Request sender |
| `fill` | Reports an executed quantity | Order owner |
| `cancelled` | Reports an unfilled market remainder | Market order sender |
| `book_update` | Shows current bids, asks and last trade | All connected clients |
| `error` | Reports a malformed message | Request sender |

A book update follows each processed request. Reset sends a book update with sequence number 0.

## 7. Rejections

Invalid orders are rejected using the applicable reason.

Examples include

- `bad_side`
- `bad_qty`
- `bad_price`
- `off_tick`
- `duplicate_client_id`
- `unknown_order`
- `already_filled`
- `already_cancelled`
- `not_owner`

Malformed messages receive an error. The server continues processing subsequent requests.

## 8. Multiple Clients

The server accepts multiple TCP connections.

A shared lock protects order processing so that two requests cannot modify the same order at the same time.

All connected clients receive updates from the same shared order book.

## 9. Disconnect and Reset

When a client disconnects, its resting orders remain available for matching.

A new connection does not inherit ownership of those orders.

Reset clears the order book, order IDs, used client IDs and last trade. The current tick is retained unless a new valid tick is supplied.

Restarting the server clears all in-memory state.

## 10. Design Decisions

### Integer Prices

Chosen to keep prices exact in paise.

Floating-point prices were avoided because rounding can affect price comparisons.

### Shared Matching State

All clients interact with one live order book.

Separate books per client were rejected because orders from different clients must be able to match.

### Locking

The server uses a lock around request processing to protect the shared book.

This keeps the implementation simple for the lab's scale. Slow client connections can delay processing because replies are sent while the lock is held.

## 11. Week 1 Engine Integration

The server imports `Book` from `book_lab/book.py`.

- `Book.new_order()` handles matching.
- `Book.cancel()` removes waiting orders.
- `Book.waiting` provides the orders used to calculate book updates.

The server retains connection ownership, client IDs, protocol validation and reply formatting.

The lab adapter also supports the Week 1 engine through its simplified protocol.

## 12. Known Limits

- The order book is stored in memory.
- Book updates contain up to five price levels per side.
- The exchange does not manage balances or inventory limits.
- The current matching implementation scans stored orders to find eligible matches.
- The exchange does not persist orders after a restart.