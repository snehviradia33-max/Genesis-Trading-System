# Exchange

The Exchange component contains the Week 1 order-book and matching-engine lab from Guide 02. The lab has Python and C++17 implementations and uses practice order files; it does not use NSE price data.

| | |
|---|---|
| Program author | @snehviradia33-max |
| Validator | @SnehaChoraria |
| Languages | Python 3 and C++17 |

## Run and test

From the repository root, run the Exchange tests:

```bash
python -m pytest tests/test_book_lab.py -q
```

Run the full project test suite with:

```bash
python -m pytest -q
```

The C++ tests run when `g++` is available.

For the guide’s command-line checks, go to `exchange/book_lab`:

```bash
python check_book.py
g++ -std=c++17 book.cpp -o demo
python check_book.py --cmd "./demo"
```

The lab’s inputs, output format, test cases, and design notes are documented in [`book_lab/README.md`](book_lab/README.md) and [`book_lab/DESIGN.md`](book_lab/DESIGN.md).

## Scope and limits

This is a file-based teaching example for one stock, whole-rupee prices, whole-share quantities, and one order at a time. It does not check account ownership or whether a buyer can afford an order. The later TCP and JSON exchange protocol is separate work.

Validation is recorded in [`book_lab/VALIDATION.md`](book_lab/VALIDATION.md).