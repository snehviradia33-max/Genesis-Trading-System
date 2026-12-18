# Complete Week 1 package (lab + review fixes), final state of every file

Extract ONCE at the repo root, then run:  python apply_updates.py   then   python -m pytest -q   (expect 68 passed)
Order no longer matters: this zip replaces week1_lab_update.zip AND week1_fixes.zip.

## NEW files
apply_updates.py  backtester/__init__.py  backtester/lab/__init__.py
backtester/lab/: lab_prices.csv expected.txt run.py run.cpp break_tests.py backtest101.py
                 make_own_lab.py own_report.py README.md VALIDATION.md
data/diagnose.py
tests/: test_lab.py test_backtest101.py test_diagnose.py test_fixes.py

## REPLACED files (already existed; fixed versions)
data/nse_download.py  data/universe.py  data/corporate_actions.py  data/checks.py

## PATCHED in place by apply_updates.py (your edits are kept)
.gitignore  README.md  VALIDATION.md  data/README.md  backtester/README.md  .github/workflows/tests.yml
