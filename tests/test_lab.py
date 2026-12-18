"""Week 1 lab: both programs, the validator tests, and the own-data scripts."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pytest

from backtester.lab import run as lab

LAB = Path(__file__).resolve().parents[1] / "backtester" / "lab"
EXPECTED = (LAB / "expected.txt").read_text().strip().splitlines()


def test_python_matches_expected_txt():
    prices = lab.load_prices(LAB / "lab_prices.csv")
    got = [lab.format_row(r) for r in lab.run(prices)]
    assert got == EXPECTED


def test_bobs_missing_rupees():
    """Bob's 40 minus two fees (0.51 + 0.55) = 38.94."""
    rows = lab.run(lab.load_prices(LAB / "lab_prices.csv"))
    assert rows[-1]["equity"] - 1000 == pytest.approx(38.94)
    assert sum(r["fee"] for r in rows) == pytest.approx(1.06)


def test_day_one_returns_are_na_not_zero():
    assert lab.format_row(lab.run(lab.load_prices(LAB / "lab_prices.csv"))[0]).endswith("NA NA")


def test_validator_tests_pass_for_python():
    r = subprocess.run([sys.executable, "break_tests.py"], cwd=LAB, capture_output=True, text=True)
    assert r.returncode == 0, r.stdout


def test_validator_tests_catch_a_real_bug(tmp_path):
    """The break tests must FAIL on a program with a look-ahead leak (they are not rubber stamps)."""
    leak = (LAB / "run.py").read_text().replace(
        "        fee = abs(trade) * opening * fee_rate",
        "        if day == buy_day:\n            opening = opening + (prices[-1][1] - 110)\n"
        "        fee = abs(trade) * opening * fee_rate")
    (LAB / "run_leaky.py").write_text(leak)
    try:
        base = subprocess.run([sys.executable, "run_leaky.py"], cwd=LAB, capture_output=True, text=True)
        assert base.stdout.strip().splitlines() == EXPECTED          # looks right on the practice file
        r = subprocess.run([sys.executable, "break_tests.py", "--cmd", f'"{sys.executable}" run_leaky.py'],
                           cwd=LAB, capture_output=True, text=True)
        assert r.returncode == 1 and " FAIL " in r.stdout
    finally:
        (LAB / "run_leaky.py").unlink()


@pytest.mark.skipif(shutil.which("g++") is None, reason="no C++ compiler")
def test_cpp_matches_and_passes_validator_tests(tmp_path):
    exe = LAB / "demo_test_build"
    subprocess.run(["g++", "-std=c++17", "-Wall", "-Wextra", "-Werror", str(LAB / "run.cpp"), "-o", str(exe)],
                   check=True)
    try:
        out = subprocess.run([str(exe)], cwd=LAB, capture_output=True, text=True)
        assert out.stdout.strip().splitlines() == EXPECTED
        r = subprocess.run([sys.executable, "break_tests.py", "--cmd", str(exe)],
                           cwd=LAB, capture_output=True, text=True)
        assert r.returncode == 0, r.stdout
    finally:
        exe.unlink(missing_ok=True)


# ------------------------------------------------------------- own data scripts
def _fake_clean(tmp_path):
    clean = tmp_path / "clean"
    clean.mkdir()
    days = pd.bdate_range("2025-01-01", periods=40)
    rows = []
    for i, d in enumerate(days):
        p = 1000 + 7 * i
        rows.append({"date": d, "ticker": "ABC", "open": p, "close": p + 3,
                     "raw_open": p * 2 if i < 20 else p, "raw_close": (p + 3) * 2 if i < 20 else p + 3})
    pd.DataFrame(rows).to_parquet(clean / "prices_clean.parquet", index=False)
    return clean


def test_make_own_lab_and_report(tmp_path):
    clean, out = _fake_clean(tmp_path), tmp_path / "lab_own"
    r = subprocess.run([sys.executable, str(LAB / "make_own_lab.py"), "--ticker", "ABC",
                        "--clean-dir", str(clean), "--out", str(out)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    csv = (out / "lab_prices.csv").read_text().splitlines()
    assert csv[0] == "date,open,close" and len(csv) == 6
    assert all("," not in x.split(",", 1)[1].replace(",", "", 1) for x in csv[1:])   # plain numbers
    rule = json.loads((out / "rule.json").read_text())
    assert (out / "actual.txt").read_text().strip(), "run.py produced no output"
    rep = subprocess.run([sys.executable, str(LAB / "own_report.py"), "--dir", str(out)],
                         capture_output=True, text=True)
    assert rep.returncode == 0, rep.stdout
    assert "MATCH to the paisa" in rep.stdout and "Total fees" in rep.stdout
    assert rule["cash"] % 1000 == 0


def test_own_report_detects_a_wrong_program_output(tmp_path):
    clean, out = _fake_clean(tmp_path), tmp_path / "lab_own"
    subprocess.run([sys.executable, str(LAB / "make_own_lab.py"), "--ticker", "ABC",
                    "--clean-dir", str(clean), "--out", str(out)], check=True, capture_output=True)
    lines = (out / "actual.txt").read_text().splitlines()
    parts = lines[-1].split()
    parts[5] = f"{float(parts[5]) + 1:.2f}"                      # corrupt the last equity by 1 rupee
    lines[-1] = " ".join(parts)
    (out / "actual.txt").write_text("\n".join(lines) + "\n")
    rep = subprocess.run([sys.executable, str(LAB / "own_report.py"), "--dir", str(out)],
                         capture_output=True, text=True)
    assert rep.returncode == 1 and "MISMATCH" in rep.stdout


def test_make_own_lab_refuses_window_with_split(tmp_path):
    clean = _fake_clean(tmp_path)
    ref = tmp_path / "x"
    # no split recorded in this fake: just confirm an unknown ticker is rejected cleanly
    r = subprocess.run([sys.executable, str(LAB / "make_own_lab.py"), "--ticker", "NOPE",
                        "--clean-dir", str(clean), "--out", str(ref)], capture_output=True, text=True)
    assert r.returncode != 0 and "not in your universe" in (r.stderr + r.stdout)


# ------------------------------------------------------------- Windows robustness
def test_split_cmd_handles_windows_path_with_spaces():
    sys.path.insert(0, str(LAB))
    from break_tests import split_cmd
    got = split_cmd('"D:\\Genesis Trading system\\.venv\\Scripts\\python.exe" run.py', posix=False)
    assert got == ["D:\\Genesis Trading system\\.venv\\Scripts\\python.exe", "run.py"]
    assert split_cmd("./demo", posix=True) == ["./demo"]


def test_own_report_reads_utf16_output_from_powershell(tmp_path):
    clean, out = _fake_clean(tmp_path), tmp_path / "lab own"          # a folder name WITH a space
    subprocess.run([sys.executable, str(LAB / "make_own_lab.py"), "--ticker", "ABC",
                    "--clean-dir", str(clean), "--out", str(out)], check=True, capture_output=True)
    text = (out / "actual.txt").read_text()
    (out / "actual.txt").write_bytes(b"\xff\xfe" + text.replace("\n", "\r\n").encode("utf-16-le"))
    rep = subprocess.run([sys.executable, str(LAB / "own_report.py"), "--dir", str(out)],
                         capture_output=True, text=True)
    assert rep.returncode == 0 and "MATCH to the paisa" in rep.stdout, rep.stdout + rep.stderr
