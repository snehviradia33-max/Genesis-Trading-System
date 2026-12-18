"""Every number printed in the Backtesting 101 reading, reproduced."""
import pytest

from backtester.lab import backtest101 as b

P = b.load()


def test_rule_a_lab_table():
    r = b.simulate(P, b.rule_a)
    assert [round(x["equity"], 2) for x in r["rows"]] == [1000.00, 1039.49, 984.49, 1033.99, 1038.94]
    assert r["fees"] == pytest.approx(1.06)
    assert b.total_return(r) == pytest.approx(0.0389, abs=1e-4)


def test_max_drawdown_5_29_percent():
    eq = b.equity_curve(b.simulate(P, b.rule_a))
    assert b.max_drawdown(eq) == pytest.approx(55 / 1039.49)


def test_account_vs_stock_return_on_day_2():
    eq = b.equity_curve(b.simulate(P, b.rule_a))
    assert b.daily_account_returns(eq)[1] == pytest.approx(0.0395, abs=1e-4)   # stock was +10%


def test_rule_b_by_hand():
    r = b.simulate(P, b.rule_b)
    rows = r["rows"]
    assert [x["shares"] for x in rows] == [0, 0, 0, 0, 5]          # buys only at day 5's open
    assert rows[-1]["cash"] == pytest.approx(449.45)
    assert rows[-1]["equity"] == pytest.approx(993.95)             # loses 6.05, as the reading says
    assert rows[-1]["fee"] == pytest.approx(0.55)


def test_benchmarks():
    assert b.buy_and_hold(P) == pytest.approx(1058.96)
    # lab rule beat cash but made 20.02 less than buying earlier
    assert b.buy_and_hold(P) - b.equity_curve(b.simulate(P, b.rule_a))[-1] == pytest.approx(20.02)


def test_rule_cannot_see_the_future():
    """The rule only ever receives closes of EARLIER days."""
    seen = []

    def spy(day, past):
        seen.append((day, list(past)))
        return 0
    b.simulate(P, spy)
    for day, past in seen:
        assert len(past) == day - 1


def test_rule_cannot_edit_history():
    def vandal(day, past):
        past.append(10 ** 9)          # tries to corrupt the engine's list
        return 0
    r = b.simulate(P, vandal)
    assert r["rows"][-1]["equity"] == 1000.0


def test_unaffordable_order_is_skipped_and_noted():
    r = b.simulate(P, b.rule_a, cash=100)
    assert len(r["skipped"]) >= 1 and all(x["shares"] == 0 for x in r["rows"])
    assert r["rows"][-1]["cash"] == 100


def test_target_not_order_does_not_pile_up():
    r = b.simulate(P, lambda day, past: 5)       # "want 5" every day
    assert [x["shares"] for x in r["rows"]] == [5, 5, 5, 5, 5]
    assert r["fees"] == pytest.approx(5 * 98 * 0.001)     # only ONE purchase was made
