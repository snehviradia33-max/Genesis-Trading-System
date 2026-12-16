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
