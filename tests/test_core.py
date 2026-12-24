from datetime import date

import pandas as pd
import pytest

from data import config
from data.adjust import apply_adjustments
from data.checks import run_checks
from data.corporate_actions import parse_purpose
from data.nse_download import bhavcopy_url, download_range, weekdays
from data.parse_bhavcopy import parse_all, read_one
from tests.helpers import make_zip, row


# ------------------------------------------------------------------ purpose parsing
@pytest.mark.parametrize("text,kind,factor", [
    ("Face Value Split (Sub-Division) - From Rs 10/- Per Share To Rs 2/- Per Share", "split", 5),
    ("Face Value Split (Sub-Division) - From Rs 5/- Per Share To Re 1/- Per Share", "split", 5),
    ("Face Value Split - From Rs.10/- Per Share To Rs.1/- Per Share", "split", 10),
    ("Bonus 1:1", "bonus", 2),
    ("Bonus issue 3:1", "bonus", 4),
    ("Bonus 1:2", "bonus", 1.5),
    ("Consolidation of Shares From Rs 1/- To Rs 10/-", "split", 0.1),
    ("Dividend - Rs 5 Per Share", "ignore", None),
    ("Rights 1:5 @ Premium Rs 100", "review", None),
    ("Demerger", "review", None),
])
def test_parse_purpose(text, kind, factor):
    k, f = parse_purpose(text)
    assert k == kind
    assert f == pytest.approx(factor) if factor is not None else f is None


# ------------------------------------------------------------------ adjustment maths
def _series(raw_prices, start="2024-01-01"):
    d = pd.bdate_range(start, periods=len(raw_prices))
    return pd.DataFrame({"date": d, "ticker": "X", "open": raw_prices, "high": raw_prices,
                         "low": raw_prices, "close": raw_prices, "volume": 100})


def test_split_removes_fake_crash():
    # price 100 -> 20 on the ex-date is a 5:1 split, not a crash
    df = _series([100, 100, 100, 20, 20, 20])
    act = pd.DataFrame([{"ticker": "X", "ex_date": df["date"][3], "factor": 5.0,
                         "kind": "split", "purpose": ""}])
    out = apply_adjustments(df, act)
    assert out["close"].tolist() == [20, 20, 20, 20, 20, 20]
    assert out["volume"].tolist() == [500, 500, 500, 100, 100, 100]
    assert out["raw_close"].tolist() == [100, 100, 100, 20, 20, 20]   # raw kept
    assert out["close"].pct_change().abs().max() == 0                 # ex-date looks ordinary


def test_several_events_multiply():
    df = _series([400, 400, 200, 100, 100])       # bonus 1:1 (x2) then split x2
    act = pd.DataFrame([
        {"ticker": "X", "ex_date": df["date"][2], "factor": 2.0, "kind": "bonus", "purpose": ""},
        {"ticker": "X", "ex_date": df["date"][3], "factor": 2.0, "kind": "split", "purpose": ""}])
    out = apply_adjustments(df, act)
    assert out["adj_factor"].tolist() == [4, 4, 2, 1, 1]
    assert out["close"].tolist() == [100, 100, 100, 100, 100]


def test_other_tickers_untouched():
    df = pd.concat([_series([100, 20]), _series([50, 50]).assign(ticker="Y")])
    act = pd.DataFrame([{"ticker": "X", "ex_date": df["date"].iloc[1], "factor": 5.0,
                         "kind": "split", "purpose": ""}])
    out = apply_adjustments(df, act)
    assert out[out.ticker == "Y"]["close"].tolist() == [50, 50]


# ------------------------------------------------------------------ parsing
def test_parse_both_formats(tmp_path):
    d1, d2 = date(2024, 7, 5), date(2024, 7, 8)
    make_zip(tmp_path / "2024-07-05.zip", d1, [row("AAA", 10), row("BBB", 20, series="BE")], "legacy")
    make_zip(tmp_path / "2024-07-08.zip", d2, [row("AAA", 11), row("BBB", 21, series="BE")], "udiff")
    out = parse_all(tmp_path, cache=False)
    assert list(out.columns)[:7] == ["date", "ticker", "open", "high", "low", "close", "volume"]
    assert out["ticker"].tolist() == ["AAA", "AAA", "BBB", "BBB"]  # BE series kept
    assert out["date"].dt.date.tolist() == [d1, d2, d1, d2]

def test_filename_date_mismatch_is_loud(tmp_path):
    make_zip(tmp_path / "2024-07-06.zip", date(2024, 7, 5), [row("AAA", 10)])
    with pytest.raises(ValueError, match="different from its filename"):
        read_one(tmp_path / "2024-07-06.zip")


# ------------------------------------------------------------------ download
def test_url_switches_format_on_8_july_2024():
    assert bhavcopy_url(date(2024, 7, 5)).endswith("cm05JUL2024bhav.csv.zip")
    assert bhavcopy_url(date(2024, 7, 8)).endswith("BhavCopy_NSE_CM_0_0_0_20240708_F_0000.csv.zip")


def test_weekdays_skip_weekends():
    assert [d.day for d in weekdays(date(2024, 7, 5), date(2024, 7, 9))] == [5, 8, 9]


class FakeResp:
    def __init__(self, code, content=b""):
        self.status_code, self.content = code, content


class FakeSession:
    def __init__(self, plan):
        self.plan, self.calls = plan, []

    def get(self, url, timeout=0):
        self.calls.append(url)
        return self.plan(url)


def test_download_skips_existing_and_remembers_404(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "RAW_DIR", tmp_path / "raw")
    monkeypatch.setattr(config, "LOG_DIR", tmp_path / "logs")

    def plan(url):
        if "08JUL" in url:
            return FakeResp(404)                       # pretend a holiday
        if "09JUL" in url:
            return FakeResp(200, b"<html>denied</html>")   # blocked page, not a zip
        return FakeResp(200, b"PK\x03\x04fake")

    s = FakeSession(plan)
    r = download_range(date(2023, 7, 7), date(2023, 7, 10), delay=0, max_retries=1, session=s)
    assert r["ok"] == 2 and r["absent"] == 0            # 7 Jul and 10 Jul ok (weekdays only)
    s2 = FakeSession(plan)
    r2 = download_range(date(2023, 7, 7), date(2023, 7, 10), delay=0, max_retries=1, session=s2)
    assert s2.calls == []                               # re-run fetched nothing
    s3 = FakeSession(lambda u: FakeResp(404))
    download_range(date(2023, 7, 11), date(2023, 7, 11), delay=0, max_retries=1, session=s3)
    s4 = FakeSession(lambda u: FakeResp(404))
    download_range(date(2023, 7, 11), date(2023, 7, 11), delay=0, max_retries=1, session=s4)
    assert s4.calls == []                               # a known-absent day is not re-requested


# ------------------------------------------------------------------ checks
def _clean_frame():
    days = pd.bdate_range("2024-01-01", periods=10)
    return pd.DataFrame({"date": days, "ticker": "X", "open": 10.0, "high": 10.5,
                         "low": 9.5, "close": 10.0, "volume": 100})


NOACT = pd.DataFrame(columns=["ticker", "ex_date", "factor", "kind", "purpose"])


def test_checks_fire_and_do_not_modify(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "LOG_DIR", tmp_path)
    monkeypatch.setattr(config, "REF_DIR", tmp_path)
    df = _clean_frame()
    market_days = pd.DatetimeIndex(df["date"])
    df = df.drop(index=[4, 5])                                  # two missing market days
    df.loc[8, "close"] = 14.0                                   # +40% jump
    df.loc[2, "high"] = 9.0                                     # high below close
    df.loc[3, "volume"] = -5
    weekend = df.iloc[[0]].assign(date=pd.Timestamp("2024-01-06"))   # a Saturday
    df = pd.concat([df, weekend, df.iloc[[1]]], ignore_index=True)  # + duplicate row
    snapshot = df.copy()
    flags = run_checks(df, market_days, NOACT)
    kinds = set(flags["check"])
    assert {"ohlc_inconsistent", "negative_volume", "duplicate_row", "not_a_weekday",
            "missing_trading_days", "move_beyond_20pct"} <= kinds
    miss = flags[flags["check"] == "missing_trading_days"]
    assert "2 missing" in miss["detail"].iloc[0]                # one run, not two flags
    pd.testing.assert_frame_equal(df, snapshot)                 # checks never fix data
    assert (flags["resolution"] == "UNRESOLVED").all()


def test_clean_data_has_no_flags(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "LOG_DIR", tmp_path)
    monkeypatch.setattr(config, "REF_DIR", tmp_path)
    df = _clean_frame()
    assert run_checks(df, pd.DatetimeIndex(df["date"]), NOACT).empty


def test_resolution_file_is_applied(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "LOG_DIR", tmp_path)
    monkeypatch.setattr(config, "REF_DIR", tmp_path)
    (tmp_path / "flag_resolutions.csv").write_text(
        "ticker,date,check,resolution\nX,2024-01-11,move_beyond_20pct,real earnings jump; kept\n")
    df = _clean_frame()
    df.loc[8, "close"] = 14.0
    df.loc[8, "high"] = 14.5
    flags = run_checks(df, pd.DatetimeIndex(df["date"]), NOACT)
    moves = flags[flags["check"] == "move_beyond_20pct"]
    by_date = moves.set_index(moves["date"].dt.strftime("%Y-%m-%d"))["resolution"]
    assert by_date["2024-01-11"] == "real earnings jump; kept"   # the day we resolved
    assert by_date["2024-01-12"] == "UNRESOLVED"                 # the fall back is still open
