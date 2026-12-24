"""Week 1, Guide 02: the order book and matching engine, and the tools around it."""
import csv
import random
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

BL = Path(__file__).resolve().parents[1] / "exchange" / "book_lab"
sys.path.insert(0, str(BL))
import book  
import book_fast  
import check_book 
import check_worksheet  

CASES = ["empty", "no_cross", "fifo", "levels", "cancel", "sweep", "my_test"]


def expected(folder):
    return (folder / "expected.txt").read_text().splitlines()


def test_main_case_matches_the_guide():
    out, _ = book.run_file(BL / "orders.txt", check=True)
    assert out == expected(BL)


def test_state_after_four_lines_is_bid_99_ask_101():
    """Section 7, step 1: run lines 1-4 only; best bid 99, best ask 101 (spread 2, mid 100)."""
    _, b = book.run_file(BL / "orders.txt", upto=4)
    assert (b.best_bid(), b.best_ask()) == (99, 101)
    text = "\n".join(book.describe_state(b))
    assert "spread: 2" in text and "mid: 100" in text and "asks @ 101: 8 shares (B:3, C:5)" in text


def test_book_after_every_line_matches_the_solution_table():
    """Section 5 of the guide, line by line (bids and asks best first, B:3 = order B has 3 waiting)."""
    bids = [[], [], [], [("D", 6)], [("D", 6)], [("D", 6)], [("D", 6)], [("D", 6), ("G", 2)],
            [("G", 1)], [("G", 1)]]
    asks = [[("A", 4)], [("B", 3), ("A", 4)], [("B", 3), ("C", 5), ("A", 4)],
            [("B", 3), ("C", 5), ("A", 4)], [("C", 2), ("A", 4)], [("A", 4)], [], [], [], []]
    traded = [0, 0, 0, 0, 6, 6, 10, 10, 17, 17]
    rows, states = check_worksheet.expected_states(BL / "orders.txt")
    assert [s[0] for s in states] == bids and [s[1] for s in states] == asks
    assert [s[2] for s in states] == traded


def test_totals_check_17_shares_and_1707_rupees():
    out, _ = book.run_file(BL / "orders.txt")
    fills = [l.split() for l in out if l.startswith("FILL")]
    assert len(fills) == 5
    assert sum(int(f[4]) for f in fills) == 17
    assert sum(int(f[3]) * int(f[4]) for f in fills) == 1707         


def test_buyers_and_sellers_both_add_up():
    """Buyers asked for 20: 17 traded, 2 expired, 1 waiting. Sellers offered 19: 17 traded, 2 cancelled."""
    out, _ = book.run_file(BL / "orders.txt")
    text = "\n".join(out)
    assert "EXPIRE F 2" in text and "CANCEL C 2" in text and "OPEN G B 99 1" in text
    assert 6 + 6 + 6 + 2 == 20 and 4 + 3 + 5 + 7 == 19             


@pytest.mark.parametrize("name", CASES)
def test_each_test_folder(name):
    out, _ = book.run_file(BL / "tests" / name / "orders.txt", check=True)
    assert out == expected(BL / "tests" / name)


def test_every_folder_passes_the_independent_rule_checks():
    for name, folder in check_book.cases():
        text = (folder / "orders.txt").read_text()
        out, _ = book.run_file(folder / "orders.txt")
        assert check_book.rule_errors(text, out) == [], name


def test_guide_command_style_works_from_inside_a_folder():
    """Section 9: cd tests/fifo ; python ../../book.py"""
    folder = BL / "tests" / "fifo"
    r = subprocess.run([sys.executable, "../../book.py"], cwd=folder, capture_output=True, text=True)
    assert r.returncode == 0 and r.stdout.splitlines() == expected(folder)


# bad input
def test_missing_file_and_bad_rows_stop_cleanly(tmp_path):
    r = subprocess.run([sys.executable, str(BL / "book.py")], cwd=tmp_path, capture_output=True, text=True)
    assert r.returncode == 1 and "Missing orders.txt" in r.stderr
    for bad in ["Q A S 1 1", "L A S 102", "L A X 102 4", "L A S 102 0", "L A S 0 4", "L A S 10x 4", "X"]:
        (tmp_path / "orders.txt").write_text("L OK S 101 1\n" + bad + "\n")
        r = subprocess.run([sys.executable, str(BL / "book.py")], cwd=tmp_path, capture_output=True, text=True)
        assert r.returncode == 1 and "Bad row on line 2" in r.stderr and r.stdout == "", bad


#  random streams
def random_stream(seed, n=80):
    r = random.Random(seed)
    ids = [f"O{i}" for i in range(r.randint(5, 40))]
    lines = []
    for _ in range(n):
        k = r.random()
        if k < 0.7:
            lines.append(f"L {r.choice(ids)} {r.choice('BS')} {r.randint(95, 105)} {r.randint(1, 9)}")
        elif k < 0.8:
            lines.append(f"M {r.choice(ids)} {r.choice('BS')} 0 {r.randint(1, 15)}")
        else:
            lines.append(f"X {r.choice(ids)}")
    return lines


def run_simple(lines):
    b, out = book.Book(check=True), []           
    for row in book.parse_orders(lines):
        out += b.process(row)
    return out + b.open_lines()


def test_simple_and_fast_engines_agree_on_random_streams():
    for seed in range(600):
        lines = random_stream(seed)
        assert run_simple(lines) == book_fast.run_lines(lines), f"seed {seed}"


def test_rules_hold_on_random_streams():
    for seed in range(300):
        lines = random_stream(seed)
        text = "\n".join(lines) + "\n"
        assert check_book.rule_errors(text, run_simple(lines)) == [], f"seed {seed}"


def test_long_streams_with_few_ids_and_tight_prices():
    for seed in range(40):
        r = random.Random(1000 + seed)
        lines = [f"L O{i} {r.choice('BS')} {r.choice([100, 101])} {r.randint(1, 4)}" if r.random() < 0.8
                 else f"M O{i} {r.choice('BS')} 0 {r.randint(1, 6)}" for i in range(400)]
        assert run_simple(lines) == book_fast.run_lines(lines)


@pytest.fixture(scope="module")
def cpp_exe(tmp_path_factory):
    if shutil.which("g++") is None:
        pytest.skip("no C++ compiler")
    exe = tmp_path_factory.mktemp("cpp") / "book_cpp"
    subprocess.run(["g++", "-std=c++17", "-Wall", "-Wextra", "-Werror", str(BL / "book.cpp"), "-o", str(exe)],
                   check=True)
    return exe


def test_cpp_passes_every_folder(cpp_exe):
    r = subprocess.run([sys.executable, str(BL / "check_book.py"), "--cmd", str(cpp_exe)],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout


def test_cpp_agrees_with_python_on_random_streams(cpp_exe, tmp_path):
    for seed in range(150):
        lines = random_stream(seed)
        f = tmp_path / "orders.txt"
        f.write_text("\n".join(lines) + "\n")
        c = subprocess.run([str(cpp_exe), str(f)], capture_output=True, text=True).stdout.splitlines()
        assert c == run_simple(lines), f"seed {seed}"


def test_cpp_rejects_bad_rows_without_printing(cpp_exe, tmp_path):
    (tmp_path / "orders.txt").write_text("L A S 102 4\nL B S 101 3x\n")
    r = subprocess.run([str(cpp_exe)], cwd=tmp_path, capture_output=True, text=True)
    assert r.returncode == 1 and r.stdout == "" and "Bad row on line 2" in r.stderr
    (tmp_path / "orders.txt").unlink()
    r = subprocess.run([str(cpp_exe)], cwd=tmp_path, capture_output=True, text=True)
    assert r.returncode == 1 and "Missing orders.txt" in r.stderr


#  the validator's tools catch real bugs
SRC = (BL / "book.py").read_text()

MUTANTS = {
    # name: (text to replace, replacement, folders that must catch it)
    "latest arrival wins a tie (<= instead of <)": (
        "o.price < best.price:      # buyer", "o.price <= best.price:      # buyer", {"fifo", "main"}),
    "partly filled order goes to the back of the queue": (
        "            self.traded += size\n",
        "            self.traded += size\n            if best.shares > 0:\n"
        "                self.waiting.remove(best); self.waiting.append(best)\n", {"fifo"}),
    "trades at the incoming order's price": (
        'f"FILL {oid} {best.id} {best.price} {size}"', 'f"FILL {oid} {best.id} {price} {size}"', {"main", "sweep"}),
    "limit prices ignored (everything crosses)": (
        '            if kind == "L":                                  # a limit is a boundary',
        '            if False:', {"no_cross", "levels", "main"}),
    "market order waits instead of expiring": (
        '        if remaining > 0:\n            if kind == "L":  ', '        if remaining > 0:\n            if True:  ', {"empty", "sweep", "main"}),
    "an ID can be reused": (
        "        if oid in self.seen:\n            return", "        if False:\n            return", {"cancel"}),
    "cancel of unknown order prints CANCEL instead of REJECT": (
        'return [f"REJECT {oid}"]            # unknown', 'return [f"CANCEL {oid} 0"]            # unknown', {"cancel", "main"}),
    "fills the whole order at one price (no sweep)": (
        "size = min(remaining, best.shares)", "size = remaining", {"sweep", "main"}),
    "seller picks the LOWEST bid": (
        "o.price > best.price:      # seller", "o.price < best.price:      # seller", {"levels"}),
}


@pytest.mark.parametrize("name", list(MUTANTS))
def test_planted_bug_is_caught(name, tmp_path):
    old, new, must_fail = MUTANTS[name]
    assert old in SRC, "mutation did not apply (the source changed)"
    mutant = tmp_path / "book_mutant.py"
    mutant.write_text(SRC.replace(old, new))
    sys.path.insert(0, str(BL))
    r = subprocess.run([sys.executable, str(BL / "check_book.py"), "--cmd", f'"{sys.executable}" {mutant}'],
                       capture_output=True, text=True)
    failed = {l.split()[0] for l in r.stdout.splitlines() if " FAIL " in l}
    assert r.returncode == 1, "the validator tools did NOT notice this bug"
    assert must_fail <= failed, f"expected {must_fail} to fail, got {failed}"


def test_rule_checker_catches_bugs_even_without_expected_txt():
    orders = "L S S 100 5\nL B B 99 5\n"
    assert check_book.rule_errors(orders, ["REST S 100 5", "REST B 99 5", "OPEN S S 100 5", "OPEN B B 99 5"]) == []
    bad = ["REST S 100 5", "FILL B S 100 5"]                    # buyer pays 100, above their limit 99
    assert any("above their limit" in e for e in check_book.rule_errors(orders, bad))
    lost = ["REST S 100 5", "REST B 99 3"]                       # shares vanish
    assert any("asked for 5" in e for e in check_book.rule_errors(orders, lost))


def test_check_book_command_splitting_survives_windows_paths_with_spaces():
    got = check_book.split_cmd('"D:\\Genesis Trading system\\.venv\\Scripts\\python.exe" book.py', posix=False)
    assert got == ["D:\\Genesis Trading system\\.venv\\Scripts\\python.exe", "book.py"]


# - the worksheet checker
def write_sheet(path, bids, asks, traded):
    rows = list(csv.DictReader(open(BL / "worksheet.csv")))
    for i, r in enumerate(rows):
        r["bids_after"], r["asks_after"], r["traded_so_far"] = bids[i], asks[i], traded[i]
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)


BIDS = ["-", "-", "-", "D:6", "D:6", "D:6", "D:6", "D:6, G:2", "G:1", "G:1"]
ASKS = ["A:4", "B:3, A:4", "B:3, C:5, A:4", "B:3, C:5, A:4", "C:2, A:4", "A:4", "-", "-", "-", "-"]
TRADED = [0, 0, 0, 0, 6, 6, 10, 10, 17, 17]


def test_blank_worksheet_is_not_marked_correct(tmp_path):
    blank = tmp_path / "blank.csv"
    write_sheet(blank, [""] * 10, [""] * 10, [""] * 10)

    problems, filled = check_worksheet.check(blank, BL / "orders.txt")
    assert filled == 0 and problems == []

    r = subprocess.run(
        [sys.executable, str(BL / "check_worksheet.py"), str(blank)],
        capture_output=True,
        text=True,
    )
    assert r.returncode == 1 and "Nothing filled in" in r.stdout


def test_correct_worksheet_passes_and_wrong_one_points_at_first_bad_line(tmp_path):
    ok = tmp_path / "ok.csv"
    write_sheet(ok, BIDS, ASKS, TRADED)
    assert check_worksheet.check(ok, BL / "orders.txt") == ([], 10)
    asks = list(ASKS)
    asks[4] = "B:3, C:5"                                         
    traded = list(TRADED)
    traded[4] = 4
    bad = tmp_path / "bad.csv"
    write_sheet(bad, BIDS, asks, traded)
    problems, _ = check_worksheet.check(bad, BL / "orders.txt")
    assert problems[0].startswith("line 5") and "asks_after" in problems[0]


def test_worksheet_accepts_dash_styles_and_semicolons():
    assert check_worksheet.parse_side("\u2014") == [] and check_worksheet.parse_side("-") == []
    assert check_worksheet.parse_side("B:3; C:5") == [("B", 3), ("C", 5)]
    with pytest.raises(ValueError):
        check_worksheet.parse_side("B 3")
