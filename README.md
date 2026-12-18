# Singularity — <OddlySpecific>

Genesis 2.0, Fintech track. Components (each folder has its own README):

| Folder | What | Builder | Validator |
|---|---|---|---|
| data/ | NSE price pipeline | | |
| backtester/ | honest backtesting engine | | |
| research/ | strategy + research note | | |
| exchange/ | order book + matching engine (C++) | | |
| bots/ | market-making bot | | |

Rules: nobody commits to `main`; every change is a pull request approved by the
component's validator. See VALIDATION.md for the checkpoint log.

## Quick start
```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r data/requirements.txt
python -m pytest
```

## Week 1 lab (backtester/lab)

```bash
cd backtester/lab
python run.py > actual.txt                 # then compare with expected.txt
python break_tests.py                      # the validator's tests A-E (+ extras)
python backtest101.py                      # the numbers from the Backtesting 101 reading
g++ -std=c++17 run.cpp -o demo && ./demo   # same output in C++
```
Own five days: `python make_own_lab.py --ticker <TICKER>` then see `backtester/lab/README.md`.
Data problems? `python -m data.diagnose` lists every inconsistency and how to fix each kind.
