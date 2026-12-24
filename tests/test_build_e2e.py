"""Whole pipeline on fake data: raw zips -> clean table -> checks -> Contract 1 csv."""
from datetime import date

import pandas as pd

from data import config
from data import build
from tests.helpers import make_zip, row


def test_full_build(tmp_path, monkeypatch):
    for name, sub in [("RAW_DIR", "raw"), ("INTERIM_DIR", "interim"), ("REF_DIR", "ref"),
                      ("CLEAN_DIR", "clean"), ("LOG_DIR", "logs")]:
        monkeypatch.setattr(config, name, tmp_path / sub)
    monkeypatch.setattr(config, "MIN_ROWS_FOR_TRADING_DAY", 5)
    (tmp_path / "ref" / "corporate_actions").mkdir(parents=True)
    (config.RAW_DIR).mkdir(parents=True)

    days = list(pd.bdate_range("2024-06-03", periods=30))     # crosses the 8 Jul 2024 format switch
    tickers = [f"T{i:02d}" for i in range(12)]
    ex_date = days[15]
    for d in days:
        rows = []
        for i, t in enumerate(tickers):
            price = 100.0 + i
            volume = 1000 * (i + 1)
            if t == "T03" and d < ex_date:
                price *= 5               # raw price is 5x higher before the split
                volume //= 5
            rows.append(row(t, price, volume))
        rows.append(row("JUNKXX", 5, 10, series="XX"))  # unsupported series must be ignored
        fmt = "udiff" if d.date() >= date(2024, 7, 8) else "legacy"
        make_zip(config.RAW_DIR / f"{d.date().isoformat()}.zip", d.date(), rows, fmt)

    (tmp_path / "ref" / "corporate_actions" / "nse.csv").write_text(
        "SYMBOL,COMPANY NAME,PURPOSE,EX-DATE\n"
        f"T03,Test Co,Face Value Split (Sub-Division) - From Rs 10/- Per Share To Rs 2/- Per Share,"
        f"{ex_date.strftime('%d-%b-%Y')}\n"
        "T05,Test Co,Dividend - Rs 5 Per Share,10-Jun-2024\n"
        "T06,Test Co,Demerger,12-Jun-2024\n")

    clean = build.run(n_per_bucket=4, min_avg_value=0, min_rows_for_day=5)

    assert clean["ticker"].nunique() == 12                     # 3 buckets x 4 = everyone
    assert "JUNKXX" not in set(clean["ticker"])
    assert clean["date"].dt.date.nunique() == 30

    # the split: raw price jumps down 5x, adjusted series is smooth, factor recorded
    t3 = clean[clean["ticker"] == "T03"]
    assert t3["adj_factor"].iloc[0] == 5.0 and t3["adj_factor"].iloc[-1] == 1.0
    assert t3["raw_close"].pct_change().min() < -0.7           # raw series shows a fake crash
    assert t3["close"].pct_change().abs().max() < 1e-9         # adjusted series does not

    # Contract 1 export
    out = pd.read_csv(config.CLEAN_DIR / "prices.csv")
    assert list(out.columns) == ["date", "ticker", "open", "high", "low", "close", "volume"]
    assert out["date"].iloc[0] == "2024-06-03"                 # ISO dates

    # the unparsed 'Demerger' went to review, not silently dropped or guessed
    review = pd.read_csv(config.LOG_DIR / "corporate_actions_review.csv")
    assert list(review["purpose"]) == ["Demerger"]
    flags = pd.read_csv(config.LOG_DIR / "validation_flags.csv")
    assert flags.empty or "move_beyond_20pct" not in set(flags["check"])   # split fully explained
    assert (config.CLEAN_DIR / "build_info.json").exists()
    assert (config.LOG_DIR / "validation_flags.csv").exists()
