"""Step 2 of the pipeline: download raw NSE daily bhavcopy files, politely.

Rules this module follows (straight from the Git + Data guide):
  * One file per trading day goes into data/raw/bhavcopy/ EXACTLY as received.
    Nothing ever edits those files.
  * A re-run never fetches what it already has.
  * One request at a time, with a pause between requests.
  * Failures are retried, then logged, so you know what you could not get.

Run it:
    python -m data.nse_download --start 2021-12-01 --end 2026-11-30
    python -m data.nse_download --start 2024-11-01 --end 2024-11-01 --also 2024-11-01
"""
from __future__ import annotations

import argparse
import logging
import os
import time
from datetime import date, timedelta
from typing import Iterable, Iterator

import requests

from data import config

log = logging.getLogger(__name__)

# A 404 is only believed to mean "no session that day" when the date is older than this.
# NSE publishes the day's file in the evening, so today's and yesterday's 404 are NOT final.
PUBLICATION_LAG_DAYS = 3
# If the first requests of a run are ALL 404, the URL pattern is almost certainly wrong.
# Stop at once and remember nothing, instead of marking hundreds of real trading days "absent".
ALL_404_LIMIT = 8

# Explicit month names: strftime("%b") depends on the computer's locale.
MONTHS = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN",
          "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]


def bhavcopy_url(d: date) -> str:
    """Pick the URL pattern for the day: old format before 8 Jul 2024, UDiFF from then on."""
    if d >= config.UDIFF_START:
        return config.NEW_URL.format(yyyymmdd=d.strftime("%Y%m%d"))
    return config.OLD_URL.format(yyyy=d.year, mon=MONTHS[d.month - 1], dd=f"{d.day:02d}")


def weekdays(start: date, end: date) -> Iterator[date]:
    """Every Monday-Friday from start to end inclusive. Holidays still appear here;
    they simply come back as 404 and are remembered as 'no file'."""
    d = start
    while d <= end:
        if d.weekday() < 5:
            yield d
        d += timedelta(days=1)


def make_session() -> requests.Session:
    """NSE turns away plain scripts, so we look like a normal browser and first
    visit the home page (which hands out the cookies the archive expects)."""
    s = requests.Session()
    s.headers.update({
        "User-Agent": ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                       "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"),
        "Accept": "*/*",
        "Accept-Language": "en-US,en;q=0.9",
    })
    try:
        s.get(config.HOME_URL, timeout=20)
    except requests.RequestException as exc:  # not fatal: the archive may still answer
        log.warning("Could not warm up NSE session: %s", exc)
    return s


# ------------------------------------------------- remembering days with no file
def _absent_path():
    return config.LOG_DIR / "no_file_dates.txt"


def _read_absent() -> set[date]:
    p = _absent_path()
    if not p.exists():
        return set()
    return {date.fromisoformat(x.strip()) for x in p.read_text().splitlines() if x.strip()}


def _remember_absent(d: date) -> None:
    config.LOG_DIR.mkdir(parents=True, exist_ok=True)
    with open(_absent_path(), "a") as f:
        f.write(d.isoformat() + "\n")


# ------------------------------------------------------------- one download
def _fetch_one(session, d: date, target, max_retries: int, delay: float) -> str:
    """Return 'ok', 'absent' (genuine 404: holiday / no session) or 'failed'."""
    url = bhavcopy_url(d)
    for attempt in range(1, max_retries + 1):
        try:
            r = session.get(url, timeout=30)
            if r.status_code == 404:
                return "absent"
            # A real file is a zip, which always starts with the bytes "PK".
            # NSE sometimes answers 200 with an HTML 'access denied' page instead.
            if r.status_code == 200 and r.content[:2] == b"PK":
                tmp = target.with_suffix(".part")
                tmp.write_bytes(r.content)
                os.replace(tmp, target)       # atomic: never leaves a half-written file
                return "ok"
            log.warning("%s attempt %d: status %s, not a zip", d, attempt, r.status_code)
        except requests.RequestException as exc:
            log.warning("%s attempt %d: %s", d, attempt, exc)
        time.sleep(delay * (2 ** attempt))    # back off: 3s, 6s, 12s ...
    return "failed"


def download_range(start: date, end: date, delay: float | None = None,
                   max_retries: int = 3, session=None,
                   extra_dates: Iterable[date] = (), today: date | None = None) -> dict:
    """Download every missing weekday in [start, end] (plus any special-session dates)."""
    delay = config.REQUEST_DELAY_SECONDS if delay is None else delay
    today = today or date.today()
    config.RAW_DIR.mkdir(parents=True, exist_ok=True)
    config.LOG_DIR.mkdir(parents=True, exist_ok=True)

    absent = _read_absent()
    days = sorted(set(weekdays(start, end)) | set(extra_dates))
    todo = [d for d in days
            if not (config.RAW_DIR / f"{d.isoformat()}.zip").exists() and d not in absent]
    log.info("%d days in range, %d still to fetch", len(days), len(todo))
    if not todo:
        return {"ok": 0, "absent": 0, "failed": [], "too_recent": []}

    session = session or make_session()
    result = {"ok": 0, "absent": 0, "failed": [], "too_recent": []}
    pending_absent: list[date] = []     # written to the log only once we trust them
    for i, d in enumerate(todo, 1):
        target = config.RAW_DIR / f"{d.isoformat()}.zip"
        status = _fetch_one(session, d, target, max_retries, delay)
        if status == "ok":
            result["ok"] += 1
        elif status == "absent":
            result["absent"] += 1
            if result["ok"] == 0 and result["absent"] >= ALL_404_LIMIT:
                raise RuntimeError(
                    f"The first {ALL_404_LIMIT} requests all returned 404 (last URL: {bhavcopy_url(d)}). "
                    "The URL pattern in data/config.py is probably wrong, or NSE blocked you. "
                    "Nothing was recorded as 'absent'. Download one file by hand and compare the URL.")
            if (today - d).days > PUBLICATION_LAG_DAYS:
                pending_absent.append(d)
            else:
                result["too_recent"].append(d)    # not final: will be retried on the next run
        else:
            result["failed"].append(d)
        if i % 25 == 0:
            log.info("progress %d/%d  %s", i, len(todo), result["ok"])
            if result["ok"] > 0:                  # files are arriving, so 404s are believable
                for x in pending_absent:
                    _remember_absent(x)
                pending_absent.clear()
        time.sleep(delay)
    for x in pending_absent:
        _remember_absent(x)

    if result["failed"]:
        failed_path = config.LOG_DIR / "download_failures.txt"
        failed_path.write_text("\n".join(x.isoformat() for x in result["failed"]) + "\n")
        log.error("%d downloads failed, listed in %s. Re-run to retry them.",
                  len(result["failed"]), failed_path)
    return result


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--start", type=date.fromisoformat, default=config.START_DATE)
    ap.add_argument("--end", type=date.fromisoformat, default=config.END_DATE)
    ap.add_argument("--also", type=date.fromisoformat, nargs="*", default=[],
                    help="extra dates to try, e.g. a special Saturday or Muhurat session")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    print(download_range(args.start, args.end, extra_dates=args.also))


if __name__ == "__main__":
    main()
