from datetime import date

import pandas as pd
import pytest

from data import config, diagnose
from tests.helpers import make_zip, row


@pytest.fixture
def messy(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "RAW_DIR", tmp_path / "raw")
    monkeypatch.setattr(config, "LOG_DIR", tmp_path / "logs")
    monkeypatch.setattr(config, "CLEAN_DIR", tmp_path / "clean")
    monkeypatch.setattr(config, "REF_DIR", tmp_path / "ref")
    monkeypatch.setattr(config, "MIN_ROWS_FOR_TRADING_DAY", 5)
    for d in (config.RAW_DIR, config.LOG_DIR, config.CLEAN_DIR, config.REF_DIR / "corporate_actions"):
        d.mkdir(parents=True)
    good = [row(f"T{i}", 100 + i) for i in range(8)]
    # Mon 3 Jun .. Fri 14 Jun 2024, with specific damage
    for d in pd.bdate_range("2024-06-03", "2024-06-14"):
        make_zip(config.RAW_DIR / f"{d.date()}.zip", d.date(), good)
    (config.RAW_DIR / "2024-06-05.zip").write_bytes(b"x" * 500)                      # corrupt zip
    (config.RAW_DIR / "2024-06-06.zip").write_bytes(b"")                              # empty file
    make_zip(config.RAW_DIR / "2024-06-07.zip", date(2024, 6, 3), good)               # wrong date inside
    make_zip(config.RAW_DIR / "2024-06-10.zip", date(2024, 6, 10), good[:2])          # partial (2 rows)
    (config.RAW_DIR / "2024-06-12.zip").unlink()                                       # never downloaded
    return tmp_path


def test_audit_raw_finds_every_kind_of_damage(messy):
    n, parsed_ok, problems = diagnose.audit_raw()
    assert n == 9 and parsed_ok == 6   # 10 weekdays - 1 deleted; 3 of the 9 are unreadable
    assert {"corrupt_zip", "not_a_zip_or_empty", "filename_date_mismatch", "few_rows", "missing_day"} \
        <= set(problems)
    assert problems["corrupt_zip"][0][0] == "2024-06-05.zip"
    assert problems["not_a_zip_or_empty"][0][0] == "2024-06-06.zip"
    assert problems["filename_date_mismatch"][0][0] == "2024-06-07.zip"
    assert problems["few_rows"][0][0] == "2024-06-10.zip"
    assert problems["missing_day"][0][0] == "2024-06-12"


def test_known_holidays_are_not_reported_missing(messy):
    (config.LOG_DIR / "no_file_dates.txt").write_text("2024-06-12\n")
    _, _, problems = diagnose.audit_raw()
    assert "missing_day" not in problems


def test_diagnose_never_modifies_data(messy):
    before = {p.name: p.read_bytes() for p in config.RAW_DIR.glob("*.zip")}
    diagnose.main(["--raw-only"])
    after = {p.name: p.read_bytes() for p in config.RAW_DIR.glob("*.zip")}
    assert before == after
    assert (config.LOG_DIR / "diagnosis.md").exists()


def _clean():
    days = pd.bdate_range("2024-01-01", periods=30)
    rows = []
    for i, d in enumerate(days):
        # RAW series: unrecorded 5:1 split on day 10 (price /5, volume x5),
        #             a -40% real drop on day 20, a recorded split on day 25
        price, vol = 500.0, 100
        if i >= 10:
            price, vol = 100.0, 500
        if i >= 20:
            price = 60.0
        for t, p, v in [("SPLITCO", price, vol), ("QUIET", 50.0, 100),
                        ("KNOWN", 400.0 if i < 25 else 80.0, 100 if i < 25 else 500)]:
            rows.append({"date": d, "ticker": t, "raw_close": p, "close": p, "raw_volume": v, "volume": v})
    return pd.DataFrame(rows)


def test_suspected_splits_found_and_recorded_ones_skipped():
    clean = _clean()
    days = sorted(clean["date"].unique())
    actions = pd.DataFrame([{"ticker": "KNOWN", "ex_date": days[25], "factor": 5.0, "kind": "split",
                             "purpose": ""}])
    sus = diagnose.suspected_splits(clean, actions)
    assert "KNOWN" not in set(sus["ticker"])                       # already recorded: not reported
    assert "QUIET" not in set(sus["ticker"])
    split = sus[(sus["ticker"] == "SPLITCO") & (sus["date"] == days[10].date())].iloc[0]
    assert split["factor_guess"] == 5 and split["confidence"] == "consistent with split"   # volume level x5 for good
    drop = sus[(sus["ticker"] == "SPLITCO") & (sus["date"] == days[20].date())].iloc[0]
    assert pd.isna(drop["factor_guess"]) and drop["confidence"] == "not split-like"


def test_reverse_split_detected():
    days = pd.bdate_range("2024-01-01", periods=12)
    rows = [{"date": d, "ticker": "REV", "raw_close": 10.0 if i < 6 else 100.0,
             "close": 1.0, "raw_volume": 1000 if i < 6 else 100, "volume": 1} for i, d in enumerate(days)]
    sus = diagnose.suspected_splits(pd.DataFrame(rows),
                                    pd.DataFrame(columns=["ticker", "ex_date", "factor", "kind", "purpose"]))
    r = sus.iloc[0]
    assert r["factor_guess"] == pytest.approx(0.1) and r["confidence"] == "consistent with split"
