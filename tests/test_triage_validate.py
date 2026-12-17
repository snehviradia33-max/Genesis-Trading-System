import pandas as pd
import pytest

from data import config, triage
from data.validate_week1 import hand_check


@pytest.fixture
def dirs(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "LOG_DIR", tmp_path / "logs")
    monkeypatch.setattr(config, "REF_DIR", tmp_path / "ref")
    config.LOG_DIR.mkdir()
    config.REF_DIR.mkdir()
    return tmp_path


def _flags(dirs):
    pd.DataFrame([
        {"date": "2024-01-06", "ticker": "AAA", "check": "not_a_weekday", "detail": "Saturday", "resolution": "UNRESOLVED"},
        {"date": "2024-02-01", "ticker": "BBB", "check": "move_beyond_20pct", "detail": "-40%", "resolution": "UNRESOLVED"},
        {"date": "2024-03-01", "ticker": "CCC", "check": "move_beyond_20pct", "detail": "+30%", "resolution": "already done"},
    ]).to_csv(config.LOG_DIR / "validation_flags.csv", index=False)
    pd.DataFrame([{"ticker": "DDD", "ex_date": "13-Sep-2023", "purpose": "Demerger", "why": "unparsed purpose"}]
                 ).to_csv(config.LOG_DIR / "corporate_actions_review.csv", index=False)


def test_worksheets_only_list_unresolved(dirs):
    _flags(dirs)
    out = triage.make_worksheets()
    assert out == {"flags": 2, "review": 1}
    ws = pd.read_csv(config.LOG_DIR / "triage_worksheet.csv", dtype=str)
    assert set(ws["ticker"]) == {"AAA", "BBB"}
    assert (ws["resolution"].fillna("") == "").all()            # blank: YOU decide
    mw = pd.read_csv(config.LOG_DIR / "manual_worksheet.csv", dtype=str)
    assert mw["ex_date"].iloc[0] == "2023-09-13"                # converted to ISO


def test_apply_copies_only_filled_rows(dirs):
    _flags(dirs)
    triage.make_worksheets()
    ws = pd.read_csv(config.LOG_DIR / "triage_worksheet.csv", dtype=str).fillna("")
    ws.loc[ws["ticker"] == "AAA", "resolution"] = "special Saturday session # kept"
    ws.to_csv(config.LOG_DIR / "triage_worksheet.csv", index=False)
    mw = pd.read_csv(config.LOG_DIR / "manual_worksheet.csv", dtype=str).fillna("")
    mw["factor"] = "2"                                            # reason missing -> must be skipped
    mw.to_csv(config.LOG_DIR / "manual_worksheet.csv", index=False)

    done = triage.apply_worksheets()
    assert done == {"flags": 1, "manual": 0, "skipped_manual": 1}
    res = pd.read_csv(config.REF_DIR / "flag_resolutions.csv", comment="#", dtype=str)
    assert list(res["ticker"]) == ["AAA"]
    assert "#" not in res["resolution"].iloc[0]                  # '#' would break the csv


def test_resolutions_flow_back_into_checks(dirs):
    """The written resolution file must be the one run_checks understands."""
    from data.checks import run_checks
    _flags(dirs)
    triage.accept_check("not_a_weekday", "special Saturday session, verified in circular", yes=True)
    days = pd.bdate_range("2024-01-01", periods=10)
    df = pd.DataFrame({"date": days, "ticker": "AAA", "open": 10.0, "high": 10.5,
                       "low": 9.5, "close": 10.0, "volume": 100})
    sat = df.iloc[[0]].assign(date=pd.Timestamp("2024-01-06"))
    df = pd.concat([df, sat], ignore_index=True)
    noact = pd.DataFrame(columns=["ticker", "ex_date", "factor", "kind", "purpose"])
    flags = run_checks(df, pd.DatetimeIndex(days), noact, write=False)
    row = flags[flags["check"] == "not_a_weekday"].iloc[0]
    assert row["resolution"] == "special Saturday session, verified in circular"


def test_accept_requires_real_reason(dirs):
    _flags(dirs)
    with pytest.raises(SystemExit):
        triage.accept_check("not_a_weekday", "ok", yes=True)


# ------------------------------------------------------------------ hand check
def _clean(raw, factor_after_first):
    d = pd.bdate_range("2024-01-01", periods=len(raw))
    adj = [factor_after_first if i < 3 else 1.0 for i in range(len(raw))]
    close = [r / a for r, a in zip(raw, adj)]
    return pd.DataFrame({"date": d, "ticker": "X", "raw_close": raw, "close": close,
                         "adj_factor": adj})


def _act(date, factor):
    return pd.DataFrame([{"ticker": "X", "ex_date": date, "factor": factor, "kind": "split", "purpose": ""}])


def test_hand_check_passes_on_correct_adjustment():
    clean = _clean([100, 101, 99, 20, 20.2, 19.9], 5.0)
    r = hand_check(clean, _act(clean["date"][3], 5.0), "X", clean["date"][3], 5.0)
    assert r["verdict"] == "PASS"
    assert r["adj_factor_recomputed"] == 5.0


def test_hand_check_catches_wrong_factor():
    clean = _clean([100, 101, 99, 20, 20.2, 19.9], 2.0)        # pipeline used 2 instead of 5
    r = hand_check(clean, _act(clean["date"][3], 2.0), "X", clean["date"][3], 2.0)
    assert r["verdict"].startswith("CHECK")
