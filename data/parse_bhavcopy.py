"""Step 3: turn raw bhavcopy zips into ONE table with ONE schema.

Output columns (the first seven are "Contract 1"):
    date, ticker, open, high, low, close, volume     + isin, value (rupees traded)

Two input formats exist:
    * legacy (before 8 Jul 2024): SYMBOL, SERIES, OPEN, ... TIMESTAMP like 05-JUL-2024
    * UDiFF  (from 8 Jul 2024):   TckrSymb, SctySrs, OpnPric, ... TradDt like 2024-07-08
We map both formats to the same column names and keep both EQ and BE series.

Dates are parsed with an EXPLICIT format, never guessed, so 03-04 can never be
read as 3 April in one file and 4 March in another.
"""
from __future__ import annotations

import logging
import zipfile
from datetime import date
from pathlib import Path

import pandas as pd

from data import config

log = logging.getLogger(__name__)

CANON = ["date", "ticker", "open", "high", "low", "close", "volume"]
EXTRA = ["isin", "value"]

LEGACY_MAP = {"SYMBOL": "ticker", "SERIES": "series", "OPEN": "open", "HIGH": "high",
              "LOW": "low", "CLOSE": "close", "TOTTRDQTY": "volume",
              "TOTTRDVAL": "value", "TIMESTAMP": "date", "ISIN": "isin"}
UDIFF_MAP = {"TckrSymb": "ticker", "SctySrs": "series", "OpnPric": "open",
             "HghPric": "high", "LwPric": "low", "ClsPric": "close",
             "TtlTradgVol": "volume", "TtlTrfVal": "value", "TradDt": "date",
             "ISIN": "isin"}
NUMERIC = ["open", "high", "low", "close", "volume", "value"]


def detect_format(columns) -> str:
    cols = {c.strip() for c in columns}
    if "TckrSymb" in cols:
        return "udiff"
    if "SYMBOL" in cols:
        return "legacy"
    raise ValueError(f"Unrecognised bhavcopy header: {sorted(cols)[:8]} ...")


def parse_frame(raw: pd.DataFrame, fmt: str | None = None) -> pd.DataFrame:
    """Map one raw bhavcopy DataFrame (all strings) to the canonical schema."""
    raw = raw.rename(columns=lambda c: c.strip())
    fmt = fmt or detect_format(raw.columns)
    mapping = LEGACY_MAP if fmt == "legacy" else UDIFF_MAP
    missing = [c for c in mapping if c not in raw.columns]
    if missing:
        raise ValueError(f"{fmt} file is missing columns {missing}")

    df = raw[list(mapping)].rename(columns=mapping)
    df["series"] = df["series"].str.strip()
    df = df[df["series"].isin(["EQ", "BE"])].copy()         # EQ and BE series are kept.
    df["ticker"] = df["ticker"].str.strip().str.upper()
    df["isin"] = df["isin"].str.strip()

    date_format = "%d-%b-%Y" if fmt == "legacy" else "%Y-%m-%d"
    df["date"] = pd.to_datetime(df["date"].str.strip(), format=date_format)

    for col in NUMERIC:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    bad = df[NUMERIC[:5]].isna().any(axis=1).sum()
    if bad:   # loud failure: fix the parser, do not quietly drop rows
        raise ValueError(f"{bad} EQ/BE rows have non-numeric price/volume")
    df["volume"] = df["volume"].astype("int64")
    return df[CANON + EXTRA]


def read_one(path: Path) -> pd.DataFrame:
    """Read one raw zip and check that the date INSIDE the file matches its filename."""
    with zipfile.ZipFile(path) as z:
        names = [n for n in z.namelist() if n.lower().endswith(".csv")]
        if not names:
            raise ValueError(f"{path.name}: no csv inside zip")
        with z.open(names[0]) as f:
            raw = pd.read_csv(f, dtype=str)
    try:
        df = parse_frame(raw)
    except ValueError as exc:
        raise ValueError(f"{path.name}: {exc}") from exc
    file_date = date.fromisoformat(path.stem)
    wrong = df.loc[df["date"].dt.date != file_date, "date"]
    if len(wrong):
        raise ValueError(f"{path.name}: contains dates different from its filename, "
                         f"e.g. {wrong.iloc[0].date()}")
    return df


def parse_all(raw_dir: Path | None = None, cache: bool = True) -> pd.DataFrame:
    """Parse every raw file into one long table, sorted by ticker then date."""
    raw_dir = raw_dir or config.RAW_DIR
    files = sorted(raw_dir.glob("*.zip"))
    if not files:
        raise FileNotFoundError(f"No raw files in {raw_dir}. Run data.nse_download first.")
    parts = []
    for i, f in enumerate(files, 1):
        parts.append(read_one(f))
        if i % 200 == 0:
            log.info("parsed %d/%d files", i, len(files))
    out = (pd.concat(parts, ignore_index=True)
             .sort_values(["ticker", "date"]).reset_index(drop=True))
    if cache:
        config.INTERIM_DIR.mkdir(parents=True, exist_ok=True)
        out.to_parquet(config.INTERIM_DIR / "parsed_all.parquet", index=False)
    return out
