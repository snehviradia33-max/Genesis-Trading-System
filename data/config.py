"""Central settings for the data pipeline.

Every path and threshold lives here so that nothing is hard-coded elsewhere.
Other modules read `config.X` at call time (not at import time), which is what
lets the tests point the pipeline at a temporary folder.
"""
from datetime import date
from pathlib import Path

# ---------------------------------------------------------------- folders
ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
RAW_DIR = DATA_DIR / "raw" / "bhavcopy"   # untouched downloads (git-ignored, rebuildable)
INTERIM_DIR = DATA_DIR / "interim"        # parsed whole-market cache (git-ignored)
REF_DIR = DATA_DIR / "reference"          # small hand-maintained files (committed)
CLEAN_DIR = DATA_DIR / "clean"            # final tables (committed if a few MB)
LOG_DIR = DATA_DIR / "logs"               # validation flags etc. (committed)

# ---------------------------------------------------------------- window
# Fixed so the build is reproducible. `update_today.py` extends it day by day.
START_DATE = date(2021, 12, 1)
END_DATE = date(2026, 11, 30)

# ---------------------------------------------------------------- NSE downloads
# NSE moved to the "UDiFF" bhavcopy format on 8 July 2024 (see the Git+Data guide).
# These templates are the part most likely to need a tweak: download ONE file
# by hand from the NSE "All Reports" page first and confirm the URL pattern.
UDIFF_START = date(2024, 7, 8)
OLD_URL = ("https://nsearchives.nseindia.com/content/historical/EQUITIES/"
           "{yyyy}/{mon}/cm{dd}{mon}{yyyy}bhav.csv.zip")
NEW_URL = ("https://nsearchives.nseindia.com/content/cm/"
           "BhavCopy_NSE_CM_0_0_0_{yyyymmdd}_F_0000.csv.zip")
HOME_URL = "https://www.nseindia.com"
REQUEST_DELAY_SECONDS = 1.5   # be polite: one request at a time, with a pause

# ---------------------------------------------------------------- universe
UNIVERSE_N_PER_BUCKET = 20        # 20 large + 20 mid + 20 small = 60 (guide wants >= 50)
UNIVERSE_SEED = 42                # fixed seed => the same 60 stocks on every rebuild
UNIVERSE_MIN_AVG_VALUE = 5_000_000  # rupees traded per day; filters out dead stocks
UNIVERSE_SELECTION_MONTHS = 12    # size/liquidity measured over the FIRST year only

# ---------------------------------------------------------------- checks
MOVE_THRESHOLD = 0.20             # flag daily moves beyond +/-20%
MIN_ROWS_FOR_TRADING_DAY = 300    # a date is a market trading day if >= this many EQ rows
COUNT_FLAG_RATIO = 0.95           # flag if rows < 95% of expected
