# Week 1, Guide 02: order book and matching engine

| | |
|---|---|
| Owner (wrote the program) | **@** |
| Validator (tries to break it) | **@** |
| Language and version | Python 3.x (`book.py`) and C++17 (`book.cpp`) |
| Data | none: the practice orders are in `orders.txt` (your NSE data is not used here) |

## Run it (in THIS folder, so the program finds `orders.txt`)

```
python book.py > actual.txt
# macOS / Linux:  diff actual.txt expected.txt
# Windows:        Compare-Object (Get-Content actual.txt) (Get-Content expected.txt)
```

C++:

```
g++ -std=c++17 book.cpp -o demo
./demo > actual.txt          # Windows: .\demo.exe > actual.txt
```

Each test folder has its own `orders.txt` and `expected.txt`. Go INTO the folder so the program
reads that folder's file:

```
cd tests/fifo
python ../../book.py          # C++:  ../../demo   (Windows: ..\..\demo.exe)
```

## Input and output format

Input, one event per line (each line arrives after the one above it):

```
L <id> <B|S> <price> <shares>     limit order
M <id> <B|S> 0 <shares>           market order (the 0 is only a placeholder; never trade at 0)
X <id>                            cancel what is left of that order
```

Output: `REST`, `FILL`, `CANCEL`, `EXPIRE`, `REJECT` lines as things happen, then one `OPEN` line per
order still waiting, in arrival order. See `DESIGN.md`, section 6. The text format is practice only
and is NOT Contract 2.

Errors: `Missing orders.txt` means you are in the wrong folder. `Bad row on line N: ...` means line N
is not a valid L, M or X line.

## Useful options (book.py)

```
python book.py --trace            both sides of the book after every line (compare with section 5 of the guide)
python book.py --state --upto 4   best bid, best ask, spread, mid and depth after the first 4 lines
python book.py --check            verify the "must be true after every line" rules while running
```

## Files

| File | What it is |
|---|---|
| `orders.txt`, `expected.txt` | the guide's ten orders and the output the program must print |
| `worksheet.csv` | YOUR hand-worked table for the ten lines (fill it in; do not copy the answers) |
| `check_worksheet.py` | checks your worksheet line by line and tells you the first line that differs |
| `book.py`, `book.cpp` | the program (the simple design: one list of waiting orders) |
| `book_fast.py` | a second, faster design, only used to cross-check the simple one |
| `check_book.py` | the validator's tool: runs the main case and every test folder, and checks the output against the rules |
| `tests/` | the six guide test folders (`empty`, `no_cross`, `fifo`, `levels`, `cancel`, `sweep`) and `my_test` |
| `DESIGN.md` | the design record (rewrite in your own words) |
| `VALIDATION.md` | the validator's log, signed |

## Your own test (`tests/my_test`)

`my_test` is a starter taken from the guide's suggestion (a sell limit waits, the bid side is empty,
a market sell arrives and must expire). Replace it with your own idea, and work out `expected.txt`
BY HAND before you run the program. Good ideas: a partly filled order that must keep its place; a
market order that sweeps three prices; a cancel of an order that was partly filled.
