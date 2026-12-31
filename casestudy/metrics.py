"""Pure calculations: performance, attribution, alpha and group comparison."""

import math

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats

TRADING_DAYS = 252


def performance(prices: pd.Series, cash: pd.Series) -> dict:
    """Total and annual return, volatility, Sharpe ratio and worst fall of a dividend-adjusted price series."""
    growth = prices.iloc[-1] / prices.iloc[0]
    years = (pd.Timestamp(prices.index[-1]) - pd.Timestamp(prices.index[0])).days / 365.25
    returns = prices.pct_change().dropna()
    excess = returns - cash.pct_change().dropna()
    return {
        "total_return": growth - 1,
        "annual_return": growth ** (1 / years) - 1,
        "volatility": returns.std() * math.sqrt(TRADING_DAYS),
        "sharpe": excess.mean() / excess.std() * math.sqrt(TRADING_DAYS),
        "max_drawdown": (prices / prices.cummax() - 1).min(),
    }


def attribution(start: dict, end: dict) -> dict:
    """Split a price change into sales per share and the price paid per dollar of sales."""
    price = end["price"] / start["price"]
    per_share = (end["sales"] / end["shares"]) / (start["sales"] / start["shares"])
    multiple = price / per_share
    return {
        "price": price - 1,
        "sales_per_share": per_share - 1,
        "multiple": multiple - 1,
        "multiple_share_of_gain": math.log(multiple) / math.log(price),
    }


def alpha(stock: pd.Series, benchmark: pd.Series, cash: pd.Series) -> dict:
    """Annual return not explained by the benchmark, with Newey-West errors (5 lags), from daily returns."""
    model = sm.OLS(stock - cash, sm.add_constant(benchmark - cash))
    fit = model.fit(cov_type="HAC", cov_kwds={"maxlags": 5})
    return {
        "annual_alpha": fit.params.iloc[0] * TRADING_DAYS,
        "t_stat": fit.tvalues.iloc[0],
        "p_value": fit.pvalues.iloc[0],
        "beta": fit.params.iloc[1],
        "r_squared": fit.rsquared,
        "days": int(fit.nobs),
    }


def compare_groups(picked: pd.Series, rest: pd.Series, draws: int = 10000, seed: int = 0) -> dict:
    """Difference in median return between two groups, with a two-sided permutation p-value."""
    pooled = np.concatenate([picked.to_numpy(), rest.to_numpy()])
    gap = np.median(picked) - np.median(rest)
    rng = np.random.default_rng(seed)
    hits = 0
    for _ in range(draws):
        rng.shuffle(pooled)
        hits += abs(np.median(pooled[: len(picked)]) - np.median(pooled[len(picked) :])) >= abs(gap)
    return {
        "picked": len(picked),
        "rest": len(rest),
        "picked_median": float(np.median(picked)),
        "rest_median": float(np.median(rest)),
        "picked_mean": float(picked.mean()),
        "rest_mean": float(rest.mean()),
        "p_value": (hits + 1) / (draws + 1),
    }


def yearly_gaps(table: pd.DataFrame, signal: str, outcome: str, average: str = "mean") -> pd.Series:
    """For each year, average outcome of companies that meet the signal minus that of those that do not."""
    averages = table.groupby(["year", signal])[outcome].agg(average).unstack()
    return averages[True] - averages[False]


def mean_gap(gaps: pd.Series) -> dict:
    """Mean of the yearly gaps with a two-sided t-test against zero and a 95% interval."""
    test = stats.ttest_1samp(gaps, 0)
    low, high = test.confidence_interval(0.95)
    return {
        "mean": gaps.mean(),
        "low": low,
        "high": high,
        "t_stat": test.statistic,
        "p_value": test.pvalue,
        "years": len(gaps),
        "years_positive": int((gaps > 0).sum()),
    }
