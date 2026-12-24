# DESIGN: the order book and matching engine (Week 1, Guide 02)

> This file describes what `book.py` / `book.cpp` actually do. The guide wants YOUR design
> record, so after you have read it, rewrite each section in your own words and change
> anything your own program does differently. The test for a good DESIGN.md (guide, section 10):
> your teammate can answer "what happens to C after line 5?" from it, without opening your code.

## 1. What this is, and what it is not

An order book is two lists of waiting orders: buyers (bids) and sellers (asks). A matching engine
decides which incoming orders trade against which waiting orders, and which keep waiting.

Left out on purpose: one stock only, whole-rupee prices, whole-share quantities, one event at a
time, input that is always well-formed, no check of who owns an order or whether a buyer can
afford it. (See section 9 for what changes later.)

## 2. The rules (agreed by owner and validator)

1. **Price-time priority.** Better price goes first. At the same price, whoever arrived first.
2. **Limit orders** are boundaries. A buy limit of 102 means "102 or less". A sell limit of 98
   means "98 or more".

   | Incoming order | Looks at first | Trades while |
   |---|---|---|
   | Limit buy | the cheapest seller | that seller's price <= the buyer's limit |
   | Limit sell | the highest buyer | that buyer's price >= the seller's limit |
   | Market buy | the cheapest seller | there are sellers left |
   | Market sell | the highest buyer | there are buyers left |

3. **Fill price.** A trade always happens at the WAITING (resting) order's price, never the
   incoming order's. Alice's limit of 102 against a seller waiting at 101 pays 101.
4. **Fill size** is the smaller of the two quantities. A partly filled order keeps its place in
   the queue. A fully filled order leaves the book.
5. **Leftovers.** A limit order that cannot trade any more waits (REST). A market order takes
   what is there and the rest disappears (EXPIRE). A market order never waits.
6. **Cancels** remove whatever is still waiting and print CANCEL with the shares removed. A cancel
   cannot undo a trade. If the ID is unknown, already filled or already cancelled: REJECT.
7. **IDs are never reused.** A new order whose ID has been used before (even if that order was
   filled, cancelled or expired) is REJECTed and changes nothing.
8. **Bad input** (a line that is not a well-formed L, M or X line, zero shares, a limit price of 0
   or less) stops the program with `Bad row on line N: ...` BEFORE anything is printed.

## 3. How the book is stored

One list of waiting orders, **in the order they arrived**, plus a set of every ID ever seen.

```
waiting = [ Order(id, side, price, shares_left, seq), ... ]   # oldest first
seen    = { every ID ever used }
```

Why this design: it is the simplest thing that can be correct, and correctness is what Week 1
is about. The arrival order is the list order, so the tie rule needs no extra data, and the final
OPEN list is simply the list.

Cost: finding the best price means looking at every waiting order, and that is repeated for every
fill. Fine for ten orders, slow for a million.

## 4. Matching (the loop)

```
while the incoming order still wants shares:
    best = best order on the OTHER side          (see the tie rule below)
    if there is none: stop
    if it is a limit order and best's price breaks the limit: stop
    size = min(shares wanted, best's shares left)
    print FILL incoming best.id best.price size
    take size off both; remove best if it has 0 left
if the incoming order still wants shares:
    limit  -> add to the list, print REST id price shares_left
    market -> print EXPIRE id shares_left
```

**The tie rule, where most bugs hide.** Scan the waiting orders oldest first and only replace the
current pick when the new one is STRICTLY better (strictly cheaper for a seller, strictly higher
for a buyer). If you also replace on an equal price, the latest arrival wins instead of the
earliest. The `fifo` test folder exists to catch exactly this.

## 5. Cancels and rejects

`X id`: look for the order in `waiting`. Found: remove it, print `CANCEL id shares_left`.
Not found: print `REJECT id`. A new order with a used ID: print `REJECT id`. Neither changes the book.

## 6. Output format

| Line | Meaning |
|---|---|
| `REST id price shares` | the order waits in the book |
| `FILL incoming resting price shares` | traded, at the resting order's price |
| `CANCEL id shares` | the shares still waiting were removed |
| `EXPIRE id shares` | a market order could not get its last shares |
| `REJECT id` | bad cancel or a reused ID; nothing changed |
| `OPEN id side price shares` | at the end, every order still waiting, in arrival order |

One input line can print several output lines (a sweep prints one FILL per order it trades with).

## 7. What was considered and rejected

| Option | Why not (for the hand-in) |
|---|---|
| A separate queue per price, a heap of prices, a dict from ID to order | Faster (best price O(log n), cancel O(1)), but more code and more places for a bug. It IS implemented in `book_fast.py` to cross-check the simple design on thousands of random streams, not as the hand-in. |
| Two sorted lists (bids and asks) | Re-sorting on every insert, and the tie rule has to be kept in the sort key. More to get wrong than a plain scan. |
| Prices as decimals | Equal prices must compare equal exactly. See section 9. |

**The guide's question: how do you remove an order from the MIDDLE of a queue without changing
anyone else's place?** Two ways. (a) Lazy deletion, used in `book_fast.py`: mark the order dead and
leave it where it is; the matching loop throws away dead orders when they reach the front of the
queue. (b) A doubly linked list plus a dict from ID to list node: unlink in O(1). A plain
array-backed queue cannot do this cheaply, because removing from the middle shifts everyone behind.

## 8. How it is tested

- The guide's ten orders (`orders.txt` / `expected.txt`), plus the six test folders and `my_test`.
- `check_book.py` also checks the OUTPUT against the rules using only `orders.txt`: every order's
  shares add up (asked = filled + expired + cancelled + still open), every fill is at the waiting
  order's price, no buyer pays above their limit, no seller gets below theirs, and the best bid
  is below the best ask at the end.
- The four things that must be true after every line are verified by `Book(check=True)`.
- Differential testing: the simple engine, `book_fast.py` and the C++ program agree on thousands
  of random order streams.
- Planted bugs (wrong tie rule, trading at the wrong price, ignoring limits, reusable IDs, ...) are
  all caught by the tools. See `tests/test_book_lab.py`.

## 9. What is missing, and what changes next

- Prices like 101.05: store the price as a whole number of TICKS (the smallest price step) instead
  of a decimal, so comparisons are exact.
- Later we must reject zero quantities, bad prices and broken rows before they touch the book.
  (This program already stops on them; the exchange must reject the single message and carry on.)
- Week 2: the exchange receives `new_order` and `cancel` messages over TCP (one JSON message per
  line) and sends back `ack`, `fill` and `book_update` (Contract 2). The matching code (`Book`,
  with no input or output inside it) is kept separate from reading and printing, so these text-file
  tests can keep running on the matching code alone. The text format here is practice only and is
  not Contract 2.
