"""The published multi-year numbers can be recomputed from the published company table."""

import json

import pandas as pd
import pytest

from casestudy.metrics import mean_gap, yearly_gaps
from casestudy.multiyear import SIGNALS
from casestudy.run import ROOT

PUBLISHED = json.loads((ROOT / "results/multiyear.json").read_text())
PANEL = pd.read_csv(ROOT / "results/multiyear_panel.csv")


@pytest.mark.parametrize("signal", SIGNALS)
@pytest.mark.parametrize("outcome", ["next_return", "next_return_vs_sector"])
def test_published_gap_matches_the_company_table(outcome, signal):
    result = mean_gap(yearly_gaps(PANEL, signal, outcome))
    assert result["mean"] == pytest.approx(PUBLISHED[outcome][signal]["mean"], abs=1e-4)
    assert result["p_value"] == pytest.approx(PUBLISHED[outcome][signal]["p_value"], abs=1e-2)


def test_published_company_years_match_the_company_table():
    assert len(PANEL) == PUBLISHED["company_years"]
