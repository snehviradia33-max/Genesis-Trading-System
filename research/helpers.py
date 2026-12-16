"""Builders for tiny fake bhavcopy files, so tests need no internet."""
import io
import zipfile

import pandas as pd

LEGACY_COLS = ["SYMBOL", "SERIES", "OPEN", "HIGH", "LOW", "CLOSE", "LAST", "PREVCLOSE",
               "TOTTRDQTY", "TOTTRDVAL", "TIMESTAMP", "TOTALTRADES", "ISIN"]


def make_zip(path, day, rows, fmt="legacy"):
    """rows: list of dicts with ticker, series, open, high, low, close, volume."""
    recs = []
    for r in rows:
        value = r["close"] * r["volume"]
        if fmt == "legacy":
            recs.append({"SYMBOL": r["ticker"], "SERIES": r.get("series", "EQ"),
                         "OPEN": r["open"], "HIGH": r["high"], "LOW": r["low"],
                         "CLOSE": r["close"], "LAST": r["close"], "PREVCLOSE": r["close"],
                         "TOTTRDQTY": r["volume"], "TOTTRDVAL": value,
                         "TIMESTAMP": day.strftime("%d-%b-%Y").upper(),
                         "TOTALTRADES": 1, "ISIN": "INE000A01010"})
        else:
            recs.append({"TradDt": day.isoformat(), "BizDt": day.isoformat(), "Sgmt": "CM",
                         "TckrSymb": r["ticker"], "SctySrs": r.get("series", "EQ"),
                         "OpnPric": r["open"], "HghPric": r["high"], "LwPric": r["low"],
                         "ClsPric": r["close"], "TtlTradgVol": r["volume"],
                         "TtlTrfVal": value, "ISIN": "INE000A01010"})
    buf = io.StringIO()
    pd.DataFrame(recs).to_csv(buf, index=False)
    with zipfile.ZipFile(path, "w") as z:
        z.writestr(f"{day.isoformat()}.csv", buf.getvalue())


def row(ticker, price, volume=1000, series="EQ"):
    return {"ticker": ticker, "series": series, "open": price, "high": price * 1.01,
            "low": price * 0.99, "close": price, "volume": volume}
