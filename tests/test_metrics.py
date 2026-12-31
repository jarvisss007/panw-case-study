"""Behaviour of the calculations the paper relies on."""

import numpy as np
import pandas as pd
import pytest

from casestudy.metrics import alpha, attribution, compare_groups, mean_gap, performance, yearly_gaps

DAYS = pd.bdate_range("2024-01-01", periods=400).strftime("%Y-%m-%d")


def test_performance_reports_return_and_worst_fall():
    prices = pd.Series([100.0, 120.0, 90.0, 150.0], index=["2024-01-01", "2024-07-01", "2025-01-01", "2026-01-01"])
    cash = pd.Series(1.0, index=prices.index)
    result = performance(prices, cash)
    assert result["total_return"] == pytest.approx(0.5)
    assert result["max_drawdown"] == pytest.approx(-0.25)
    assert result["annual_return"] == pytest.approx(1.5**0.5 - 1, abs=1e-3)


def test_attribution_parts_multiply_back_to_the_price_change():
    start = {"price": 100.0, "sales": 1000.0, "shares": 50.0}
    end = {"price": 300.0, "sales": 1500.0, "shares": 60.0}
    parts = attribution(start, end)
    assert parts["sales_per_share"] == pytest.approx(0.25)
    assert (1 + parts["sales_per_share"]) * (1 + parts["multiple"]) == pytest.approx(3.0)
    assert parts["multiple_share_of_gain"] == pytest.approx(np.log(2.4) / np.log(3.0))


def test_alpha_recovers_a_known_beta_and_excess_return():
    rng = np.random.default_rng(1)
    market = pd.Series(rng.normal(0, 0.01, 400), index=DAYS)
    stock = 1.5 * market + 0.001 + rng.normal(0, 0.0001, 400)
    result = alpha(stock, market, pd.Series(0.0, index=DAYS))
    assert result["beta"] == pytest.approx(1.5, abs=0.01)
    assert result["annual_alpha"] == pytest.approx(0.252, abs=0.01)


@pytest.mark.parametrize("shift, significant", [(0.0, False), (1.0, True)])
def test_compare_groups_separates_a_real_gap_from_noise(shift, significant):
    rng = np.random.default_rng(2)
    picked, rest = pd.Series(rng.normal(shift, 0.5, 80)), pd.Series(rng.normal(0, 0.5, 300))
    assert (compare_groups(picked, rest)["p_value"] < 0.05) == significant


def test_yearly_gaps_compare_groups_within_each_year():
    table = pd.DataFrame(
        {
            "year": [2011, 2011, 2011, 2012, 2012],
            "signal": [True, True, False, True, False],
            "outcome": [0.10, 0.30, 0.05, -0.10, 0.10],
        }
    )
    assert yearly_gaps(table, "signal", "outcome").to_dict() == pytest.approx({2011: 0.15, 2012: -0.20})


def test_mean_gap_matches_the_textbook_t_statistic():
    result = mean_gap(pd.Series([0.01, 0.03, 0.02, 0.04]))
    assert result["mean"] == pytest.approx(0.025)
    assert result["t_stat"] == pytest.approx(0.025 / (np.std([1, 3, 2, 4], ddof=1) / 100 / 2))
    assert result["years"] == 4 and result["years_positive"] == 4
