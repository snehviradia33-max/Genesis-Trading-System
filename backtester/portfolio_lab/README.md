# Week 2, Guide 01: multi-stock backtester

Open a terminal inside this W2Guide01 folder. Nothing extra to install.

## Run a reference engine
The last two numbers are the fee rate and the slippage rate.

    Python   python reference/replay.py prices.csv weights.csv 0.001 0
    R        Rscript reference/replay.R prices.csv weights.csv 0.001 0
    C++      g++ -std=c++17 reference/replay.cpp -o demo
             ./demo prices.csv weights.csv 0.001 0          (Windows: .\demo.exe)
    Rust     rustc reference/replay.rs -o rustdemo
             ./rustdemo prices.csv weights.csv 0.001 0      (Windows: .\rustdemo.exe)

Your output should match expected/base.txt. Swap weights.csv for hold.csv
or cross.csv and compare with expected/hold.txt or expected/cross.txt.

Output lines:
    FILL date ticker shares price fee     (shares < 0 means a sale)
    DAY  date cash equity                 (at the close)

## Make your own weights files
`strategy` is a small Contract 1 program in Python:

    python strategy --data prices.csv --out myhold.csv
    python strategy --data prices.csv --out mycross.csv --mode cross

Write to a new file name so you don't overwrite weights.csv.

## Check an engine
    python verify.py                         checks reference/replay.py
    python verify.py Rscript reference/replay.R
    python verify.py ./demo                  (Windows: .\demo.exe)
    python verify.py python my_engine.py     your own engine

It runs every folder in tests/ and prints PASS or FAIL with the first
wrong line. No Python? Run each tests/ folder by hand: its rates.txt
holds the fee and slippage, and its expected.txt the right output.
duplicate, missing and overweight must stop with an error.

## What this lab leaves out
Two made-up stocks with a price on every day. No splits, dividends,
delistings, borrowing or volume limits. The replay command and the
tests/ folders are for practice only; the hidden tests use Contract 1.
