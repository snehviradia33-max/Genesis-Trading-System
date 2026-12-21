# VALIDATION: order book and matching engine (Week 1, Guide 02)

Written by the VALIDATOR (the teammate who did not write the program).
For each folder: write down what SHOULD happen BEFORE you run it. Then run, then compare.

- Program author: **@**
- Validator: **@**
- Language tested: **Python / C++**
- Date: **YYYY-MM-DD**

## 1. Predictions, then results

`python check_book.py` (or `--cmd "./demo"` for C++) runs all of these. `--md` prints the table.

| Folder | What it catches | PREDICTION (written before running) | Result | If it failed: first different line, the cause, the fix |
|---|---|---|---|---|
| main | the guide's ten orders | | | |
| empty | a market order on an empty book that waits instead of expiring | | | |
| no_cross | a buyer who trades above their limit | | | |
| fifo | the wrong order winning a tie at the same price | | | |
| levels | a seller who trades below their limit | | | |
| cancel | cancelling the same order twice, or reusing an ID | | | |
| sweep | filling a whole order at one price when it should walk through several | | | |
| my_test | the author's own test | | | |

If a test fails: keep the output. Find the FIRST line that differs and draw the book just before it.
Is the wrong order first? Is the price wrong? Did a filled order stay in the book?

## 2. Things that must be true after every line

Tick each one after checking it (`python book.py --check` verifies the first three while running).

- [ ] Every waiting order has more than 0 shares.
- [ ] No ID appears twice in the book.
- [ ] If both sides have orders, the best bid is below the best ask (otherwise they should have traded).
- [ ] Every fill takes the same number of shares off the buyer and the seller.

## 3. Checks on the ten-order example

| Check | Result | Notes |
|---|---|---|
| Five fills: 3 + 3 + 4 + 6 + 1 = 17 shares | | |
| Money traded: 6 x 101 + 4 x 102 + 7 x 99 = 1,707 | | |
| Buyers asked for 20: 17 traded + 2 expired + 1 waiting | | |
| Sellers offered 19: 17 traded + 2 cancelled | | |
| The author's hand-worked `worksheet.csv` agrees with the program (`python check_worksheet.py`) | | |
| Asked the author (without code): "what happens to C after line 5?" Did DESIGN.md answer it? | | |

## 4. Reading the code

(What did you look for that the tests cannot see? The tie rule, the fill price, what happens to a
partly filled order, where an ID is recorded as used.)

## 5. What I did NOT check

(An honest gap is better than a silent one.)

## Sign-off

Validator: **@**          Date: **YYYY-MM-DD**
