"""Behaviour of the check on companies without price data."""

import pandas as pd
import pytest

from casestudy.multiyear import eligible, fill_missing, variants


def test_fill_missing_uses_the_year_average_plus_a_shift_by_group():
    table = pd.DataFrame(
        {
            "year": [2011, 2011, 2011, 2011, 2012],
            "all_three": [True, False, True, False, True],
            "next_return": [0.10, 0.30, None, None, 0.50],
        }
    )
    filled = fill_missing(table, met=0.05, rest=-0.05)
    assert filled["next_return"].tolist() == pytest.approx([0.10, 0.30, 0.25, 0.15, 0.50])
    assert table["next_return"].isna().sum() == 2


def company_years(**changes):
    row = {"year": 2020, "ticker": "A", "price_ticker": "A", "sector": "S", "cik": 1.0, "next_return": 0.1}
    row |= {"equity": 10.0, "debt": 2.0, "debt_year_ago": 4.0, "income": 2.0, "income_year_ago": 1.0}
    row |= {"debt_tags": "LongTermDebt", "debt_tags_year_ago": "LongTermDebt"}
    return pd.DataFrame([row, row | changes])


@pytest.mark.parametrize("bad", [{"debt": -1.0}, {"equity": -1.0}, {"debt_year_ago": 0.0}, {"debt": None}])
def test_eligible_drops_rows_that_cannot_be_scored(bad):
    assert len(eligible(company_years(**bad))) == 1


def test_missing_debt_counts_as_zero_only_in_the_zero_debt_check():
    table = company_years(debt=None, debt_year_ago=None, debt_tags=None, debt_tags_year_ago=None)
    assert len(eligible(table)) == 1
    checked = variants(table)["missing_debt_is_zero"]
    assert len(checked) == 2 and checked["debt_falling"].tolist() == [True, False]


def test_same_tags_check_drops_rows_whose_debt_definition_changed():
    assert len(variants(company_years(debt_tags="DebtCurrent"))["same_debt_tags"]) == 1
