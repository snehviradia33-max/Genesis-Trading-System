# Validation summary  (2026-12-23 15:52)

## Split / bonus checks (step 14)
2/3 passed

| ticker    | ex_date    |   factor |   implied_drop |   adj_factor_stored |   adj_return_on_ex | verdict                                                          |
|:----------|:-----------|---------:|---------------:|--------------------:|-------------------:|:-----------------------------------------------------------------|
| CUPID     | 2024-04-04 |       20 |         19.051 |                 100 |             0.0498 | PASS                                                             |
| THEMISMED | 2023-10-10 |       10 |         10.202 |                  10 |            -0.0198 | PASS                                                             |
| BBOX      | 2022-05-13 |        5 |          4.168 |                   5 |             0.1995 | CHECK (raw drop 4.17x vs factor 5; adjusted ex-date move +20.0%) |

## Second source (step 13)
20 random rows compared: {'OK': 18, 'no Yahoo bar': 2}
Mismatches need a look: see data/logs/second_source_report.csv

## Flags
9 total, 0 unresolved
