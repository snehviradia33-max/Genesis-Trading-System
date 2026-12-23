# Data diagnosis

## 1. Raw files
1233 files found, 1233 parsed cleanly.
No problems found in the raw files.

## 2. Clean table
71609 rows, 60 stocks, 2021-12-01 to 2026-11-30.

Validation flags: 9 total, 0 unresolved. By check:
check
missing_trading_days    1
move_beyond_20pct       8

Stocks with the most flags (fix the CAUSE per stock first):
ticker
VIVIMEDLAB    2
ASTEC         1
NECLIFE       1
OFSS          1
TVTODAY       1

### Suspected unrecorded splits / bonuses
Large moves with no recorded corporate action. CONFIRM each on the NSE corporate-actions page before adding it.
    ticker       date  prev_close   close  price_ratio  volume_level_change  factor_guess            confidence
ADVANIHOTR 2022-02-09      106.75   85.40         1.25                12.53           NaN        not split-like
      APCL 2025-02-14      145.48  120.46         1.21                 2.54           NaN        not split-like
     ASTEC 2023-03-29     1092.00 1310.40         0.83                 1.31           NaN        not split-like
BANDHANBNK 2026-07-22      208.83  173.50         1.20                 0.97           NaN        not split-like
  BFINVEST 2023-01-03      350.50  420.60         0.83                 3.18           NaN        not split-like
     CUPID 2022-05-06      343.05  282.45         1.21                 0.17           NaN        not split-like
     CUPID 2026-01-02      524.90  419.95         1.25                 3.54           NaN        not split-like
  EMAMIPAP 2025-08-25       97.10  116.52         0.83                 1.92           NaN        not split-like
EXCELINDUS 2025-02-10     1374.75 1108.70         1.24                 1.01           NaN        not split-like
   HERANBA 2023-01-30      466.15  372.95         1.25                 3.25           NaN        not split-like
  KPITTECH 2026-07-01      671.55  557.55         1.20                 3.17           NaN        not split-like
   NECLIFE 2025-07-08       23.13   18.50         1.25                 0.93           NaN        not split-like
      OFSS 2024-01-18     5086.20 6545.50         0.78                 0.90           NaN        not split-like
   POKARNA 2025-04-03     1193.20  954.60         1.25                 1.90           NaN        not split-like
   TVTODAY 2023-02-13      307.65  230.85         1.33                 0.14           NaN        not split-like
 UNIONBANK 2024-06-04      170.00  139.00         1.22                 0.53           NaN        not split-like
      VEDL 2026-04-30      773.60  271.55         2.85                 3.32           3.0 consistent with split
VIVIMEDLAB 2022-06-20       10.50    8.40         1.25                 3.52           NaN        not split-like
VIVIMEDLAB 2025-12-18        9.80   26.60         0.37                 0.05           NaN        not split-like
     WENDT 2025-05-15    10460.00 8702.50         1.20                42.70           NaN        not split-like
    WHEELS 2024-05-21      586.40  705.75         0.83                 4.14           NaN        not split-like
WINDMACHIN 2023-11-13       70.85   88.10         0.80                 2.39           NaN        not split-like

Candidate lines for data/reference/manual_actions.csv (symbol,ex_date,factor,reason):
VEDL,2026-04-30,3,unrecorded split/bonus confirmed on NSE (EDIT: add the announcement)

21 move(s) do not look like a common ratio: real news, a demerger or a bad tick. Look each up; do not delete real moves.
