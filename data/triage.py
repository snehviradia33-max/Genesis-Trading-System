"""Step 12 helper: turn the two to-do lists into worksheets, then apply YOUR decisions.

The script never decides anything for you. It only does the bookkeeping:

  python -m data.triage                  1. build worksheets from the latest build
  (edit the 'resolution' / 'factor' + 'reason' columns in the worksheets)
  python -m data.triage --apply          2. copy the filled-in rows into
                                            data/reference/flag_resolutions.csv and
                                            data/reference/manual_actions.csv
  python -m data.build                   3. rebuild; unresolved flags should shrink

Bulk option (only after you have LOOKED at the rows of that check):
  python -m data.triage --accept not_a_weekday --reason "special Saturday session, row kept"
It lists the rows first and asks for confirmation (use --yes to skip the question).

Worksheets live in data/logs/:
  triage_worksheet.csv   one row per UNRESOLVED flag (fill the 'resolution' column)
  manual_worksheet.csv   one row per unparsed corporate action (fill 'factor' AND 'reason')
"""
from __future__ import annotations

import argparse

import pandas as pd

from data import config

FLAG_COLS = ["ticker", "date", "check", "resolution"]
MANUAL_COLS = ["symbol", "ex_date", "factor", "reason"]

HINTS = {
    "move_beyond_20pct": "Look up the announcement. Unadjusted split/bonus -> add to manual_actions; "
                         "demerger or real news move -> keep and say so",
    "missing_trading_days": "Suspended? Moved EQ->BE? Failed download? Re-run the downloader first",
    "not_a_weekday": "Check the NSE circular for a special session; if real, keep the row",
    "duplicate_row": "Find out WHY (overlapping files, ticker rename clash) before touching it",
    "ohlc_inconsistent": "Compare the row with a second source; fix in the parser, not by hand",
    "non_positive_price": "Parser or source error: fix the parser",
    "negative_volume": "Parser or source error: fix the parser",
    "row_count": "Explain with late listings / delistings; otherwise find missing files",
}


def _clean_text(s: str) -> str:
    """'#' starts a comment in our reference csvs, so it must not appear in a reason."""
    return " ".join(str(s).replace("#", "no.").split())


def _read_ref(path, cols) -> pd.DataFrame:
    if path.exists():
        df = pd.read_csv(path, comment="#", dtype=str).fillna("")
        if not df.empty:
            return df
    return pd.DataFrame(columns=cols)


def _write_ref(path, df: pd.DataFrame, header_comment: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        f.write(header_comment.rstrip("\n") + "\n")
        df.to_csv(f, index=False)


def _date10(s: pd.Series) -> pd.Series:
    return s.fillna("").astype(str).str[:10]


# -------------------------------------------------------------- 1. build worksheets
def make_worksheets() -> dict:
    config.LOG_DIR.mkdir(parents=True, exist_ok=True)
    out = {"flags": 0, "review": 0}

    fpath = config.LOG_DIR / "validation_flags.csv"
    if fpath.exists():
        flags = pd.read_csv(fpath, dtype=str).fillna("")
        todo = flags[flags["resolution"] == "UNRESOLVED"].copy()
        todo["date"] = _date10(todo["date"])
        todo["hint"] = todo["check"].map(HINTS).fillna("")
        todo["resolution"] = ""
        todo = todo[["ticker", "date", "check", "detail", "hint", "resolution"]]
        todo.to_csv(config.LOG_DIR / "triage_worksheet.csv", index=False)
        out["flags"] = len(todo)
        if len(todo):
            print("Unresolved flags by check:")
            print(todo.groupby("check").size().sort_values(ascending=False).to_string(), "\n")

    rpath = config.LOG_DIR / "corporate_actions_review.csv"
    if rpath.exists():
        rev = pd.read_csv(rpath, dtype=str).fillna("")
        if len(rev):
            iso = pd.to_datetime(rev["ex_date"], format="%d-%b-%Y", errors="coerce")
            rev["ex_date"] = iso.dt.strftime("%Y-%m-%d").fillna(rev["ex_date"])
            ws = pd.DataFrame({"symbol": rev["ticker"], "ex_date": rev["ex_date"],
                               "purpose_from_nse": rev["purpose"], "factor": "", "reason": ""})
            ws.to_csv(config.LOG_DIR / "manual_worksheet.csv", index=False)
            out["review"] = len(ws)
    print(f"Worksheets written to {config.LOG_DIR}: "
          f"{out['flags']} flag(s), {out['review']} corporate action(s) to review.")
    return out


# ------------------------------------------------------------ 2. apply your decisions
def apply_worksheets() -> dict:
    done = {"flags": 0, "manual": 0, "skipped_manual": 0}

    wpath = config.LOG_DIR / "triage_worksheet.csv"
    if wpath.exists():
        ws = pd.read_csv(wpath, dtype=str).fillna("")
        ws = ws[ws["resolution"].str.strip() != ""].copy()
        if len(ws):
            ws["resolution"] = ws["resolution"].map(_clean_text)
            new = ws[FLAG_COLS]
            ref_path = config.REF_DIR / "flag_resolutions.csv"
            old = _read_ref(ref_path, FLAG_COLS)
            merged = (pd.concat([old, new], ignore_index=True)
                        .drop_duplicates(["ticker", "date", "check"], keep="last"))
            _write_ref(ref_path, merged,
                       "# ticker,date(YYYY-MM-DD or blank),check,resolution  "
                       "(what you decided about each flag)")
            done["flags"] = len(new)

    mpath = config.LOG_DIR / "manual_worksheet.csv"
    if mpath.exists():
        ws = pd.read_csv(mpath, dtype=str).fillna("")
        filled = ws[(ws["factor"].str.strip() != "") & (ws["reason"].str.strip() != "")]
        half = ws[(ws["factor"].str.strip() != "") ^ (ws["reason"].str.strip() != "")]
        done["skipped_manual"] = len(half)
        if len(half):
            print(f"WARNING: {len(half)} manual row(s) have only one of factor/reason; "
                  "both are required, so they were skipped.")
        if len(filled):
            new = pd.DataFrame({"symbol": filled["symbol"].str.upper(),
                                "ex_date": filled["ex_date"],
                                "factor": filled["factor"].astype(float).astype(str),
                                "reason": filled["reason"].map(_clean_text)})
            ref_path = config.REF_DIR / "manual_actions.csv"
            old = _read_ref(ref_path, MANUAL_COLS)
            merged = (pd.concat([old, new], ignore_index=True)
                        .drop_duplicates(["symbol", "ex_date"], keep="last"))
            _write_ref(ref_path, merged,
                       "# symbol,ex_date(YYYY-MM-DD),factor,reason  "
                       "(every row needs a written reason)")
            done["manual"] = len(new)
    print(f"Applied {done['flags']} flag resolution(s) and {done['manual']} manual action(s). "
          "Now run: python -m data.build")
    return done


# --------------------------------------------------------------- bulk accept (careful)
def accept_check(check: str, reason: str, ticker: str | None = None,
                 yes: bool = False) -> int:
    if len(reason.strip()) < 10:
        raise SystemExit("Give a real reason (at least 10 characters).")
    fpath = config.LOG_DIR / "validation_flags.csv"
    flags = pd.read_csv(fpath, dtype=str).fillna("")
    sel = flags[(flags["resolution"] == "UNRESOLVED") & (flags["check"] == check)]
    if ticker:
        sel = sel[sel["ticker"] == ticker.upper()]
    if sel.empty:
        print("Nothing unresolved matches that.")
        return 0
    print(sel[["ticker", "date", "check", "detail"]].to_string(index=False))
    if not yes and input(f"\nMark these {len(sel)} row(s) resolved with your reason? [y/N] ").lower() != "y":
        print("Cancelled.")
        return 0
    new = pd.DataFrame({"ticker": sel["ticker"], "date": _date10(sel["date"]),
                        "check": check, "resolution": _clean_text(reason)})
    ref_path = config.REF_DIR / "flag_resolutions.csv"
    old = _read_ref(ref_path, FLAG_COLS)
    merged = (pd.concat([old, new], ignore_index=True)
                .drop_duplicates(["ticker", "date", "check"], keep="last"))
    _write_ref(ref_path, merged, "# ticker,date(YYYY-MM-DD or blank),check,resolution  "
                                 "(what you decided about each flag)")
    print(f"{len(new)} row(s) added. Now run: python -m data.build")
    return len(new)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--apply", action="store_true", help="copy filled-in worksheet rows into reference files")
    ap.add_argument("--accept", metavar="CHECK", help="bulk-resolve every unresolved flag of this check")
    ap.add_argument("--reason", help="your written reason (required with --accept)")
    ap.add_argument("--ticker", help="limit --accept to one ticker")
    ap.add_argument("--yes", action="store_true", help="skip the confirmation question")
    a = ap.parse_args()
    if a.accept:
        if not a.reason:
            raise SystemExit("--accept needs --reason \"...\"")
        accept_check(a.accept, a.reason, a.ticker, a.yes)
    elif a.apply:
        apply_worksheets()
    else:
        make_worksheets()


if __name__ == "__main__":
    main()
