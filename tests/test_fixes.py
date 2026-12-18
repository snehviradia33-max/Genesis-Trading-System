"""Regression tests for problems found in the review of Week 0/1 (each one failed before the fix)."""
import contextlib
import io
import json
import random
import shutil
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

from data import config, diagnose
from data.checks import run_checks
from data.corporate_actions import load_actions
from data.nse_download import download_range

LAB = Path(__file__).resolve().parents[1] / "backtester" / "lab"
sys.path.insert(0, str(LAB))
import own_report  # noqa: E402
import run as labrun  # noqa: E402


class Resp:
    def __init__(self, code, content=b""):
        self.status_code, self.content = code, content


class Session:
    def __init__(self, plan):
        self.plan, self.calls = plan, 0

    def get(self, url, timeout=0):
        self.calls += 1
        return self.plan(url)


@pytest.fixture
def dl(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "RAW_DIR", tmp_path / "raw")
    monkeypatch.setattr(config, "LOG_DIR", tmp_path / "logs")
    return tmp_path


def _recorded(tmp):
    p = tmp / "logs" / "no_file_dates.txt"
    return p.read_text().split() if p.exists() else []


# ------------------------------------------------------------- F1 downloader
def test_wrong_url_aborts_fast_and_records_nothing(dl):
    s = Session(lambda url: Resp(404))
    with pytest.raises(RuntimeError, match="URL pattern"):
        download_range(date(2023, 1, 2), date(2023, 12, 29), delay=0, max_retries=1, session=s,
                       today=date(2026, 12, 18))
    assert s.calls == 8                      # stopped after 8 requests, not 260
    assert _recorded(dl) == []               # so fixing the URL and re-running works


def test_recent_404_is_retried_next_time_not_remembered(dl):
    """Running before NSE publishes today's file must not blacklist today."""
    def plan(url):
        return Resp(200, b"PK..") if any(x in url for x in ("20261214", "20261215")) else Resp(404)
    r = download_range(date(2026, 12, 14), date(2026, 12, 18), delay=0, max_retries=1,
                       session=Session(plan), today=date(2026, 12, 18))
    assert r["ok"] == 2 and len(r["too_recent"]) == 3
    assert _recorded(dl) == []
    # later in the evening the file exists: the same call now fetches it
    r2 = download_range(date(2026, 12, 14), date(2026, 12, 18), delay=0, max_retries=1,
                        session=Session(lambda u: Resp(200, b"PK..")), today=date(2026, 12, 18))
    assert r2["ok"] == 3


def test_old_holidays_are_remembered_once_files_are_arriving(dl):
    def plan(url):
        return Resp(404) if "26JAN2023" in url else Resp(200, b"PK..")      # 26 Jan: Republic Day (old URL style)
    r = download_range(date(2023, 1, 23), date(2023, 1, 27), delay=0, max_retries=1,
                       session=Session(plan), today=date(2026, 12, 18))
    assert r["ok"] == 4 and _recorded(dl) == ["2023-01-26"]


# ------------------------------------------------------------- F2 renames and corporate actions
def test_action_filed_under_old_symbol_applies_to_renamed_stock(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "REF_DIR", tmp_path / "ref")
    monkeypatch.setattr(config, "LOG_DIR", tmp_path / "logs")
    (config.REF_DIR / "corporate_actions").mkdir(parents=True)
    (config.REF_DIR / "ticker_map.csv").write_text("old_ticker,new_ticker,note\nOLDCO,NEWCO,renamed\n")
    (config.REF_DIR / "corporate_actions" / "n.csv").write_text(
        "SYMBOL,PURPOSE,EX-DATE\nOLDCO,Bonus 1:1,10-Jan-2023\n")
    (config.REF_DIR / "manual_actions.csv").write_text(
        "symbol,ex_date,factor,reason\nOLDCO,2022-05-02,2,confirmed on NSE\n")
    actions, _ = load_actions(["NEWCO"])
    assert sorted(actions["factor"]) == [2.0, 2.0] and set(actions["ticker"]) == {"NEWCO"}


# ------------------------------------------------------------- F5 partial-day rows
def test_rows_on_a_date_the_market_did_not_count_are_flagged(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "LOG_DIR", tmp_path)
    monkeypatch.setattr(config, "REF_DIR", tmp_path)
    days = pd.bdate_range("2024-01-01", periods=10)
    df = pd.DataFrame({"date": days, "ticker": "X", "open": 10.0, "high": 10.5, "low": 9.5,
                       "close": 10.0, "volume": 100})
    market_days = pd.DatetimeIndex([d for d in days if d != days[4]])
    noact = pd.DataFrame(columns=["ticker", "ex_date", "factor", "kind", "purpose"])
    flags = run_checks(df, market_days, noact, write=False)
    f = flags[flags["check"] == "date_not_a_market_day"]
    assert len(f) == 1 and f["date"].iloc[0] == days[4]


# ------------------------------------------------------------- F6 split vs crash
NOACT = pd.DataFrame(columns=["ticker", "ex_date", "factor", "kind", "purpose"])


def _series(vols):
    d = pd.bdate_range("2024-01-01", periods=len(vols))
    return pd.DataFrame([{"date": x, "ticker": "T", "raw_close": 100.0 if i < 8 else 50.0, "close": 1.0,
                          "raw_volume": v, "volume": 1} for i, (x, v) in enumerate(zip(d, vols))])


def test_crash_with_fading_volume_is_not_called_a_split():
    spike_then_fade = [1000] * 8 + [9000, 4000, 1800, 1200, 1000, 1000, 1000, 1000]
    sus = diagnose.suspected_splits(_series(spike_then_fade), NOACT)
    assert sus["confidence"].iloc[0] == "possible (volume did not shift, or too little data after)"


def test_real_split_with_permanent_volume_shift_is_recognised():
    permanent = [1000] * 8 + [2000] * 8
    sus = diagnose.suspected_splits(_series(permanent), NOACT)
    assert sus["confidence"].iloc[0] == "consistent with split" and sus["factor_guess"].iloc[0] == 2


# ------------------------------------------------------------- F3 + F4 the lab
@pytest.mark.parametrize("kwargs", [
    {"shares_to_trade": -5}, {"shares_to_trade": 0}, {"buy_day": 4, "sell_day": 2},
    {"buy_day": 3, "sell_day": 3}, {"cash": 0}, {"fee_rate": 1.5}])
def test_run_py_refuses_rules_the_lab_does_not_allow(kwargs):
    with pytest.raises(ValueError):
        labrun.run(labrun.load_prices(LAB / "lab_prices.csv"), **kwargs)


def test_own_report_never_crashes_on_rounding():
    crashes = 0
    for t in range(150):
        random.seed(t)
        px = [(f"2026-01-{5 + i:02d}", round(random.uniform(50, 3000), 2), round(random.uniform(50, 3000), 2))
              for i in range(5)]
        n, bd = random.randint(1, 40), random.randint(1, 3)
        sd = random.randint(bd + 1, 5)
        d = Path(tempfile.mkdtemp())
        (d / "lab_prices.csv").write_text("date,open,close\n" + "\n".join(f"{a},{b},{c}" for a, b, c in px) + "\n")
        rows = labrun.run(px, 1e6, bd, sd, n)
        (d / "actual.txt").write_text("\n".join(labrun.format_row(r) for r in rows) + "\n")
        (d / "rule.json").write_text(json.dumps({"cash": 1e6, "shares": n, "buy_day": bd, "sell_day": sd,
                                                 "fee": 0.001}))
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                own_report.report(d)
        except Exception:
            crashes += 1
        shutil.rmtree(d)
    assert crashes == 0


@pytest.mark.skipif(shutil.which("g++") is None, reason="no C++ compiler")
def test_cpp_rejects_garbage_arguments_and_nonsense_rules():
    exe = LAB / "demo_fix_test"
    subprocess.run(["g++", "-std=c++17", "-Wall", "-Wextra", "-Werror", str(LAB / "run.cpp"), "-o", str(exe)],
                   check=True)
    try:
        for args in (["--shares", "abc"], ["--shares", "5x"], ["--shares", "-5"],
                     ["--buy-day", "4", "--sell-day", "2"], ["--cash", "0"], ["--fee", "2"]):
            r = subprocess.run([str(exe), *args], cwd=LAB, capture_output=True, text=True)
            assert r.returncode != 0 and r.stderr.strip() and not r.stdout, args
    finally:
        exe.unlink(missing_ok=True)
