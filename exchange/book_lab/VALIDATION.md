# Exchange Validation: Week 1, Guide 02

**Program author:** @snehviradia33-max  
**Validator:** @SnehaChoraria  
**Languages:** Python 3 and C++17  
**Date tested:** 2026-12-24

## Automated tests

The full project test suite reported **103 passed, 4 warnings**. The Exchange checks also passed all eight cases in both Python and C++.

| Case | Prediction before rerun | Python | C++17 |
|---|---|---|---|
| `main` | Five fills total 17 shares; traded value is 1,707; C’s remaining 2 shares are cancelled. | PASS | PASS |
| `cancel` | K’s first cancel succeeds; repeated cancel, reused ID, and unknown ID are rejected. | PASS | PASS |
| `empty` | The market buy expires all 3 shares; nothing rests. | PASS | PASS |
| `fifo` | The earliest sell, Z, fills first at 100. | PASS | PASS |
| `levels` | C sells 1 share to A at 100; the remaining 2 rest at 99. | PASS | PASS |
| `my_test` | S1 rests at 101; market sell S2 expires because there are no buyers. | PASS | PASS |
| `no_cross` | The 102 buy and 103 sell do not cross; both rest without a fill. | PASS | PASS |
| `sweep` | The market buy fills 1 share at 100 and 2 at 103, then expires its remaining share. | PASS | PASS |

## Ten-order example

| Check | Result | Notes |
|---|---|---|
| Five fills total 17 shares | PASS | `3 + 3 + 4 + 6 + 1 = 17` |
| Total traded value is 1,707 | PASS | `6 × 101 + 4 × 102 + 7 × 99 = 1,707` |
| Buyers: 20 asked = 17 traded + 2 expired + 1 waiting | PASS | Totals match |
| Sellers: 19 offered = 17 traded + 2 cancelled | PASS | Totals match |
| `worksheet.csv` agrees with the program | PASS | `check_worksheet.py` reported all 10 lines correct |
| The design explains what happens to C after line 5 | PASS | C has 2 shares left at 101; line 6 cancels them |

## Invariants checked

- [x] Every waiting order has more than 0 shares.
- [x] No ID appears twice in the book.
- [x] If both sides have orders, the best bid is below the best ask.
- [x] Each fill removes the same number of shares from buyer and seller.

## Code review notes

The Python and C++ implementations follow price-time priority. Fills use the resting order’s price. Partly filled orders keep their place, and an ID cannot be reused after it has been seen.

## What I did not check

TCP/JSON exchange behavior, multi-stock routing, account ownership, and buyer affordability are outside this Week 1 file-based lab.

## Sign-off

**Validator:** @SnehaChoraria — **Signed off**  
**Date:** 2026-12-24