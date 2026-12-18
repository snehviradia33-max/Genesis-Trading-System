"""Find EVERY inconsistency in your NSE data in one pass, and say how to fix each kind.

    python -m data.diagnose                 # raw files + clean table (if built)
    python -m data.diagnose --raw-only      # before you have built anything
    python -m data.diagnose --examples 20   # show more examples per problem

Why this exists: data.build stops at the first bad file. This tool does not stop; it lists
all problems grouped by cause, so you fix causes, not rows. It NEVER changes any data.
Report: data/logs/diagnosis.md   (paste the top of it if you ask someone for help).

Part 1 - raw files   corrupt zips, unknown headers, filename/date mismatches, partial
                     files, non-numeric prices, duplicates, days never downloaded.
Part 2 - clean table the validation flags grouped, and SUSPECTED UNRECORDED SPLITS:
                     a price drop that matches a common split/bonus ratio (2, 3, 5, 10 ...)
                     on a day with no recorded action. It prints the manual_actions.csv line
                     to consider. It is a suggestion: confirm on the NSE corporate-actions page.
"""
from __future__ import annotations

import argparse
import zipfile
from collections import defaultdict
from datetime import date, timedelta

import pandas as pd

from data import config
from data.corporate_actions import load_actions
from data.parse_bhavcopy import detect_format, read_one

FIX = {
    "corrupt_zip": "Delete that file from data/raw/bhavcopy and re-run data.nse_download (it re-fetches missing days).",
    "not_a_zip_or_empty": "Same: usually an 'access denied' page saved by mistake. Delete and re-download.",
    "unknown_header": "NSE may have changed its format. Open the file, compare with the maps in parse_bhavcopy.py.",
    "filename_date_mismatch": "The file is saved under the wrong date. Delete it and re-download that date.",
    "bad_numbers": "Open the file and look at the rows named; fix the parser if NSE uses a new notation.",
    "few_rows": "Possibly a partial download or a special/half session. Re-download; if it stays small, note it.",
    "duplicate_symbols": "Same symbol twice in one file. Look at the rows before deciding anything.",
    "format_vs_date": "The header style does not match the date (legacy vs UDiFF cut-over is 8 Jul 2024). Check the URL used.",
    "missing_day": "Never downloaded or failed. Re-run data.nse_download for the range (holidays become 'no file').",
    "other": "Read the message; send it to your teammate or me.",
}
COMMON_FACTORS = [1.5, 2, 2.5, 3, 4, 5, 6, 8, 10, 20, 50]


def _classify(msg: str) -> str:
    m = msg.lower()
    if "different from its filename" in m:
        return "filename_date_mismatch"
    if "unrecognised bhavcopy header" in m or "missing columns" in m:
        return "unknown_header"
    if "non-numeric" in m:
        return "bad_numbers"
    return "other"


# --------------------------------------------------------------------- part 1
def audit_raw(raw_dir=None, min_rows=None):
    raw_dir = raw_dir or config.RAW_DIR
    min_rows = min_rows or config.MIN_ROWS_FOR_TRADING_DAY
    problems = defaultdict(list)
    good_dates, n_files = [], 0
    files = sorted(raw_dir.glob("*.zip")) if raw_dir.exists() else []
    for f in files:
        n_files += 1
        if f.stat().st_size < 100:
            problems["not_a_zip_or_empty"].append((f.name, f"{f.stat().st_size} bytes"))
            continue
        try:
            with zipfile.ZipFile(f) as z:
                names = [n for n in z.namelist() if n.lower().endswith(".csv")]
                if not names:
                    problems["corrupt_zip"].append((f.name, "no csv inside"))
                    continue
                with z.open(names[0]) as fh:
                    header = pd.read_csv(fh, nrows=0).columns
            fmt = detect_format(header)
        except zipfile.BadZipFile:
            problems["corrupt_zip"].append((f.name, "BadZipFile"))
            continue
        except Exception as exc:
            problems[_classify(str(exc))].append((f.name, str(exc)[:120]))
            continue
        try:
            file_date = date.fromisoformat(f.stem)
        except ValueError:
            problems["other"].append((f.name, "filename is not YYYY-MM-DD.zip"))
            continue
        if (fmt == "legacy") == (file_date >= config.UDIFF_START):
            problems["format_vs_date"].append((f.name, f"{fmt} header on {file_date}"))
        try:
            df = read_one(f)
        except Exception as exc:
            problems[_classify(str(exc))].append((f.name, str(exc)[:160]))
            continue
        good_dates.append(file_date)
        if len(df) < min_rows:
            problems["few_rows"].append((f.name, f"{len(df)} EQ rows"))
        dup = int(df.duplicated("ticker").sum())
        if dup:
            problems["duplicate_symbols"].append((f.name, f"{dup} repeated symbols"))

    # days that were never obtained: weekdays in range, not downloaded, not recorded as 'no file'
    if files:
        have = {date.fromisoformat(f.stem) for f in files if len(f.stem) == 10}
        absent_file = config.LOG_DIR / "no_file_dates.txt"
        absent = ({date.fromisoformat(x) for x in absent_file.read_text().split()}
                  if absent_file.exists() else set())
        lo, hi = min(have), max(have)
        d = lo
        while d <= hi:
            if d.weekday() < 5 and d not in have and d not in absent:
                problems["missing_day"].append((d.isoformat(), "no file and not recorded as a holiday"))
            d += timedelta(days=1)
    return n_files, len(good_dates), problems


# --------------------------------------------------------------------- part 2
def suspected_splits(clean: pd.DataFrame, actions: pd.DataFrame, move=None, tol=0.08):
    """Large one-day price moves on days with no recorded action, matched to common ratios."""
    move = move or config.MOVE_THRESHOLD
    price_col = "raw_close" if "raw_close" in clean.columns else "close"
    vol_col = "raw_volume" if "raw_volume" in clean.columns else "volume"
    s = clean.sort_values(["ticker", "date"]).copy()
    s["prev_p"] = s.groupby("ticker")[price_col].shift()
    s["prev_v"] = s.groupby("ticker")[vol_col].shift()
    s["ratio"] = s["prev_p"] / s[price_col]                 # >1 means the price fell
    s = s[s["prev_p"].notna() & ((s["ratio"] > 1 + move) | (s["ratio"] < 1 / (1 + move)))]
    known = defaultdict(list)
    for a in actions.itertuples():
        known[a.ticker].append(a.ex_date)
    vols = {t: g.set_index("date")[vol_col] for t, g in clean.sort_values("date").groupby("ticker")}
    out = []
    for r in s.itertuples():
        if any(abs((r.date - e).days) <= 5 for e in known.get(r.ticker, [])):
            continue                                         # an action is already recorded nearby
        ratio = r.ratio
        match = None
        for f in COMMON_FACTORS:
            if ratio > 1 and abs(ratio / f - 1) <= tol:
                match = f
            elif ratio < 1 and abs((1 / ratio) / f - 1) <= tol:
                match = 1 / f
            if match:
                break
        # A split moves the volume LEVEL for good (x factor on every later day). A crash on news
        # spikes the volume and then fades back within a few days. So compare the SETTLED level
        # (days 3-10 after) with the level before. With fewer than 3 settled days we cannot tell.
        v = vols[r.ticker]
        pos = v.index.get_loc(r.date)
        before = v.iloc[max(0, pos - 10):pos]        # the 10 days before the event
        after = v.iloc[pos + 3:pos + 11]             # skip 3 noisy days, then up to 8 settled days
        persist = (after.median() / before.median()
                   if len(before) >= 3 and len(after) >= 3 and before.median() > 0 else float("nan"))
        persistent = match is not None and persist == persist and abs(persist / match - 1) < 0.35
        out.append({"ticker": r.ticker, "date": r.date.date(), "prev_close": r.prev_p,
                    "close": getattr(r, price_col), "price_ratio": round(ratio, 2),
                    "volume_level_change": round(persist, 2) if persist == persist else None,
                    "factor_guess": match,
                    "confidence": ("consistent with split" if persistent else
                                   "possible (volume did not shift, or too little data after)" if match else "not split-like")})
    return pd.DataFrame(out)


def audit_clean():
    path = config.CLEAN_DIR / "prices_clean.parquet"
    if not path.exists():
        return None, None, None
    clean = pd.read_parquet(path)
    actions, _ = load_actions(clean["ticker"].unique())
    flags_path = config.LOG_DIR / "validation_flags.csv"
    flags = pd.read_csv(flags_path) if flags_path.exists() else None
    return clean, flags, suspected_splits(clean, actions, tol=0.08)


# --------------------------------------------------------------------- report
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--raw-only", action="store_true")
    ap.add_argument("--examples", type=int, default=8)
    a = ap.parse_args(argv)
    lines = ["# Data diagnosis", ""]

    n, good, problems = audit_raw()
    lines += ["## 1. Raw files", f"{n} files found, {good} parsed cleanly."]
    if n == 0:
        lines.append(f"No files in {config.RAW_DIR}. Run python -m data.nse_download first.")
    if not problems:
        lines.append("No problems found in the raw files.")
    for kind, items in sorted(problems.items(), key=lambda kv: -len(kv[1])):
        lines += ["", f"### {kind}: {len(items)} file(s)", f"FIX: {FIX[kind]}"]
        lines += [f"- {name}: {detail}" for name, detail in items[:a.examples]]
        if len(items) > a.examples:
            lines.append(f"- ... and {len(items) - a.examples} more")

    if not a.raw_only:
        clean, flags, sus = audit_clean()
        lines += ["", "## 2. Clean table"]
        if clean is None:
            lines.append("Not built yet (data/clean/prices_clean.parquet missing).")
        else:
            lines.append(f"{len(clean)} rows, {clean['ticker'].nunique()} stocks, "
                         f"{clean['date'].min().date()} to {clean['date'].max().date()}.")
            if flags is not None and len(flags):
                un = flags[flags["resolution"] == "UNRESOLVED"]
                lines += ["", f"Validation flags: {len(flags)} total, {len(un)} unresolved. By check:",
                          flags.groupby("check").size().to_string()]
                worst = flags.groupby("ticker").size().sort_values(ascending=False).head(5)
                lines += ["", "Stocks with the most flags (fix the CAUSE per stock first):", worst.to_string()]
            lines += ["", "### Suspected unrecorded splits / bonuses"]
            if sus is None or sus.empty:
                lines.append("None found: every big move already has a recorded action nearby.")
            else:
                lines.append("Large moves with no recorded corporate action. CONFIRM each on the NSE "
                             "corporate-actions page before adding it.")
                lines.append(sus.to_string(index=False))
                lines += ["", "Candidate lines for data/reference/manual_actions.csv "
                              "(symbol,ex_date,factor,reason):"]
                for r in sus[sus["factor_guess"].notna()].itertuples():
                    lines.append(f"{r.ticker},{r.date},{r.factor_guess:g},"
                                 f"unrecorded {'split/bonus' if r.factor_guess > 1 else 'consolidation'} "
                                 f"confirmed on NSE (EDIT: add the announcement)")
                rest = sus[sus["factor_guess"].isna()]
                if len(rest):
                    lines += ["", f"{len(rest)} move(s) do not look like a common ratio: real news, a "
                                  "demerger or a bad tick. Look each up; do not delete real moves."]

    text = "\n".join(lines)
    config.LOG_DIR.mkdir(parents=True, exist_ok=True)
    (config.LOG_DIR / "diagnosis.md").write_text(text + "\n")
    print(text)
    print(f"\n(report saved to {config.LOG_DIR / 'diagnosis.md'})")
    return problems


if __name__ == "__main__":
    main()
