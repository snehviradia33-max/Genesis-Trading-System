# Week 0/1 review fixes

## REPLACE these existing files (commit your current state first; review with `git diff`)
data/nse_download.py            404s no longer poison the log; aborts on a wrong URL
data/universe.py                + ticker_rename_map() (prices and corporate actions share it)
data/corporate_actions.py       renames applied to action symbols and manual_actions.csv
data/checks.py                  + date_not_a_market_day check (keeps your day_of_week fix)
data/diagnose.py                split detector compares settled volume level, honest labels
backtester/lab/run.py           refuses short selling, sell-before-buy, cash <= 0, bad fee
backtester/lab/run.cpp          same rules + strict argument parsing
backtester/lab/break_tests.py   + tests H (shares -5) and I (sell before buy): 11 tests
backtester/lab/own_report.py    no more crash from rounding in actual.txt
tests/test_diagnose.py          label rename only ("likely" -> "consistent with split")

## NEW
tests/test_fixes.py             regression tests, one per problem found
