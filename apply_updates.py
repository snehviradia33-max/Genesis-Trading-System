"""Apply the Week 1 lab changes to the files you ALREADY have, without overwriting your edits.

    python apply_updates.py            # run from the repo root
    python apply_updates.py --dry-run  # show what would change, change nothing

Every edit is an ADDITION guarded by a marker, so running it twice does nothing the
second time. Your names, handles and sign-offs in these files are never touched.

  .gitignore                    + compiled lab binaries
  README.md                     + 'Week 1 lab' quick start
  VALIDATION.md                 + a section that points to backtester/lab/VALIDATION.md
  data/README.md                + the diagnose tool
  backtester/README.md          filled in (only if it is still the one-line stub)
  .github/workflows/tests.yml   + a job that compiles the C++ lab program and diffs expected.txt
"""
import argparse
from pathlib import Path

ROOT = Path.cwd()

GITIGNORE = """
# --- Week 1 lab: compiled C++ binaries
demo
demo.exe
backtester/**/demo
backtester/**/demo_test_build
"""

README = """
## Week 1 lab (backtester/lab)

```bash
cd backtester/lab
python run.py > actual.txt                 # then compare with expected.txt
python break_tests.py                      # the validator's tests A-E (+ extras)
python backtest101.py                      # the numbers from the Backtesting 101 reading
g++ -std=c++17 run.cpp -o demo && ./demo   # same output in C++
```
Own five days: `python make_own_lab.py --ticker <TICKER>` then see `backtester/lab/README.md`.
Data problems? `python -m data.diagnose` lists every inconsistency and how to fix each kind.
"""

VALIDATION = """
## backtester/lab: Week 1 lab
The detailed log (tests A-E on the practice file, own five days, sign-off) lives in
`backtester/lab/VALIDATION.md` and `backtester/lab_own/VALIDATION.md`.
- Builder: @        Validator: @        Signed: (yes/no, date)
"""

DATA_README = """
## Finding every inconsistency at once
```bash
python -m data.diagnose              # audits all raw files and the clean table; never changes data
python -m data.diagnose --raw-only   # before the first build
```
Report: `data/logs/diagnosis.md`. It groups problems by CAUSE (corrupt zips, wrong-date files,
unknown headers, partial files, days never downloaded) and lists SUSPECTED UNRECORDED SPLITS with a
candidate `manual_actions.csv` line to confirm against NSE. Fix causes in code or by re-downloading,
never by hand-editing rows.
"""

BACKTESTER_README = """# backtester

| Folder | What |
|---|---|
| `lab/` | Week 1 lab: the smallest backtester (`run.py`, `run.cpp`), the validator's break tests, and the Backtesting 101 companion engine |
| `lab_own/` | created by `lab/make_own_lab.py`: your own five days |

The Week 2 backtester grows out of `lab/backtest101.py`: a rule is only ever given yesterday's
closes, decisions are filled at the next open, and orders are targets, not "buy 5 every day".

Owner / validator / how to run / known limits: fill in as you go.
"""

JOB = """
  cpp-lab:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: g++ -std=c++17 -Wall -Wextra -Werror backtester/lab/run.cpp -o demo
      - run: cd backtester/lab && ../../demo > /tmp/actual.txt && diff /tmp/actual.txt expected.txt
"""


def append_once(path, marker, block, dry):
    p = ROOT / path
    if not p.exists():
        print(f"SKIP   {path}: not found (create it first)")
        return
    text = p.read_text(encoding="utf-8")
    if marker in text:
        print(f"OK     {path}: already has it")
        return
    print(f"UPDATE {path}: adding a block")
    if not dry:
        p.write_text(text.rstrip("\n") + "\n" + block, encoding="utf-8")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--dry-run", action="store_true")
    dry = ap.parse_args().dry_run

    append_once(".gitignore", "Week 1 lab: compiled C++ binaries", GITIGNORE, dry)
    append_once("README.md", "## Week 1 lab (backtester/lab)", README, dry)
    append_once("VALIDATION.md", "## backtester/lab: Week 1 lab", VALIDATION, dry)
    append_once("data/README.md", "## Finding every inconsistency at once", DATA_README, dry)
    append_once(".github/workflows/tests.yml", "cpp-lab:", JOB, dry)

    bp = ROOT / "backtester" / "README.md"
    if not bp.exists() or len(bp.read_text(encoding="utf-8").strip().splitlines()) <= 3:
        print("UPDATE backtester/README.md: replacing the stub")
        if not dry:
            bp.parent.mkdir(exist_ok=True)
            bp.write_text(BACKTESTER_README, encoding="utf-8")
    elif "lab_own/" in bp.read_text(encoding="utf-8"):
        print("OK     backtester/README.md: already has it")
    else:
        print("UPDATE backtester/README.md: you edited it, so a block is appended")
        if not dry:
            bp.write_text(bp.read_text(encoding="utf-8").rstrip("\n") + "\n\n" + BACKTESTER_README.split("\n", 1)[1],
                          encoding="utf-8")


if __name__ == "__main__":
    main()
