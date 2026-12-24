# Data diagnosis

## 1. Raw files
1233 files found, 1233 parsed cleanly.
No problems found in the raw files.

## 2. Clean table
69697 rows, 60 stocks, 2021-12-01 to 2026-11-30.

Validation flags: 54 total, 54 unresolved. By check:
check
missing_trading_days    27
move_beyond_20pct       26
row_count                1

Stocks with the most flags (fix the CAUSE per stock first):
ticker
NECLIFE       7
ASAHISONG     5
BBOX          4
SARLAPOLY     4
WEIZMANIND    4

### Suspected unrecorded splits / bonuses
Large moves with no recorded corporate action. CONFIRM each on the NSE corporate-actions page before adding it.
    ticker       date  prev_close   close  price_ratio  volume_level_change  factor_guess                                                confidence
ADVANIHOTR 2022-02-09      106.75   85.40         1.25                12.53           NaN                                            not split-like
ADVANIHOTR 2024-03-20      162.05   75.90         2.14                 1.29      2.000000 possible (volume did not shift, or too little data after)
      APCL 2025-02-14      145.48  120.46         1.21                 2.54           NaN                                            not split-like
 ASAHISONG 2024-12-02      520.90  403.50         1.29                 0.16           NaN                                            not split-like
 ASAHISONG 2025-08-18      452.85  298.50         1.52                 0.16      1.500000 possible (volume did not shift, or too little data after)
     ASTEC 2023-03-29     1092.00 1310.40         0.83                 1.31           NaN                                            not split-like
BANDHANBNK 2026-07-22      208.83  173.50         1.20                 0.97           NaN                                            not split-like
      BBOX 2022-05-13      696.10  167.00         4.17                 4.85      4.000000                                     consistent with split
  BFINVEST 2023-01-03      350.50  420.60         0.83                 3.18           NaN                                            not split-like
     CUPID 2022-05-06      343.05  282.45         1.21                 0.17           NaN                                            not split-like
     CUPID 2024-10-28      933.10   74.06        12.60                 2.31           NaN                                            not split-like
     CUPID 2026-01-02      524.90  419.95         1.25                 3.54           NaN                                            not split-like
     CUPID 2026-03-09      402.20   91.60         4.39                 4.94           NaN                                            not split-like
DREDGECORP 2024-10-08     1385.15 1098.20         1.26                 0.20           NaN                                            not split-like
  EMAMIPAP 2025-08-25       97.10  116.52         0.83                 1.92           NaN                                            not split-like
EXCELINDUS 2025-02-10     1374.75 1108.70         1.24                 1.01           NaN                                            not split-like
   HERANBA 2023-01-30      466.15  372.95         1.25                 3.25           NaN                                            not split-like
   HERANBA 2025-06-30      235.42  342.60         0.69                 1.19      0.666667 possible (volume did not shift, or too little data after)
  KPITTECH 2026-07-01      671.55  557.55         1.20                 3.17           NaN                                            not split-like
   NECLIFE 2025-07-08       23.13   18.50         1.25                 0.71           NaN                                            not split-like
   NECLIFE 2025-11-10       19.88   14.89         1.34                 0.63           NaN                                            not split-like
   NECLIFE 2026-02-24       21.04   12.29         1.71                 0.05           NaN                                            not split-like
   NECLIFE 2026-08-17       13.56   11.23         1.21                 0.97           NaN                                            not split-like
      OFSS 2024-01-18     5086.20 6545.50         0.78                 0.90           NaN                                            not split-like
   POKARNA 2025-04-03     1193.20  954.60         1.25                 1.90           NaN                                            not split-like
 SARLAPOLY 2025-03-25      114.88   81.88         1.40                 0.18      1.500000 possible (volume did not shift, or too little data after)
      SBCL 2022-10-12      652.30  454.55         1.44                 0.18      1.500000 possible (volume did not shift, or too little data after)
 THEMISMED 2023-10-10     1842.50  180.60        10.20                 7.42     10.000000                                     consistent with split
   TVTODAY 2023-02-13      307.65  230.85         1.33                 0.14           NaN                                            not split-like
 UNIONBANK 2024-06-04      170.00  139.00         1.22                 0.53           NaN                                            not split-like
       VBL 2022-06-06     1100.45  733.05         1.50                 1.35      1.500000                                     consistent with split
       VBL 2023-06-15     1615.00  827.20         1.95                 1.78      2.000000                                     consistent with split
       VBL 2024-09-12     1569.15  645.60         2.43                 2.15      2.500000                                     consistent with split
      VEDL 2026-04-30      773.60  271.55         2.85                 3.32      3.000000                                     consistent with split
VIVIMEDLAB 2022-06-20       10.50    8.40         1.25                 3.52           NaN                                            not split-like
VIVIMEDLAB 2025-12-26        9.80   20.59         0.48                 0.13      0.500000 possible (volume did not shift, or too little data after)
WEIZMANIND 2024-01-31      143.45  111.70         1.28                 0.25           NaN                                            not split-like
     WENDT 2025-05-15    10460.00 8702.50         1.20                42.70           NaN                                            not split-like
    WHEELS 2024-05-21      586.40  705.75         0.83                 4.14           NaN                                            not split-like
WINDMACHIN 2023-11-13       60.90   88.10         0.69                 0.29      0.666667 possible (volume did not shift, or too little data after)
     WIPRO 2024-12-03      584.55  291.65         2.00                 1.35      2.000000                                     consistent with split

Candidate lines for data/reference/manual_actions.csv (symbol,ex_date,factor,reason):
ADVANIHOTR,2024-03-20,2,unrecorded split/bonus confirmed on NSE (EDIT: add the announcement)
ASAHISONG,2025-08-18,1.5,unrecorded split/bonus confirmed on NSE (EDIT: add the announcement)
BBOX,2022-05-13,4,unrecorded split/bonus confirmed on NSE (EDIT: add the announcement)
HERANBA,2025-06-30,0.666667,unrecorded consolidation confirmed on NSE (EDIT: add the announcement)
SARLAPOLY,2025-03-25,1.5,unrecorded split/bonus confirmed on NSE (EDIT: add the announcement)
SBCL,2022-10-12,1.5,unrecorded split/bonus confirmed on NSE (EDIT: add the announcement)
THEMISMED,2023-10-10,10,unrecorded split/bonus confirmed on NSE (EDIT: add the announcement)
VBL,2022-06-06,1.5,unrecorded split/bonus confirmed on NSE (EDIT: add the announcement)
VBL,2023-06-15,2,unrecorded split/bonus confirmed on NSE (EDIT: add the announcement)
VBL,2024-09-12,2.5,unrecorded split/bonus confirmed on NSE (EDIT: add the announcement)
VEDL,2026-04-30,3,unrecorded split/bonus confirmed on NSE (EDIT: add the announcement)
VIVIMEDLAB,2025-12-26,0.5,unrecorded consolidation confirmed on NSE (EDIT: add the announcement)
WINDMACHIN,2023-11-13,0.666667,unrecorded consolidation confirmed on NSE (EDIT: add the announcement)
WIPRO,2024-12-03,2,unrecorded split/bonus confirmed on NSE (EDIT: add the announcement)

27 move(s) do not look like a common ratio: real news, a demerger or a bad tick. Look each up; do not delete real moves.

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

