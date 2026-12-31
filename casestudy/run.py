"""Run the study and write results/results.json and results/screen.csv."""

import json
import logging
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

from casestudy import charts, sources
from casestudy.metrics import alpha, attribution, compare_groups, performance

LOG = logging.getLogger("casestudy")
ROOT = Path(__file__).resolve().parents[1]
FIRST, LAST = "2024-06-27", "2026-12-30"
FUNDS = ["PANW", "CIBR", "QQQ", "SPY", "BIL"]
NOW, YEAR_AGO = "CY2024Q1I", "CY2023Q1I"
TOTAL_DEBT = ["LongTermDebt", "DebtLongtermAndShorttermCombinedAmount"]
LONG_DEBT = ["LongTermDebtNoncurrent", "LongTermDebtAndCapitalLeaseObligations", "ConvertibleDebtNoncurrent"]
SHORT_DEBT = [
    "LongTermDebtCurrent",
    "DebtCurrent",
    "ConvertibleDebtCurrent",
    "LongTermDebtAndCapitalLeaseObligationsCurrent",
]


def debt(period: str) -> pd.DataFrame:
    """Debt per company and the SEC tags it came from: the reported total, or long-term plus short-term parts."""
    tags = {tag: sources.frame(tag, period) for tag in TOTAL_DEBT + LONG_DEBT + SHORT_DEBT}

    def first(names: list[str]) -> pd.DataFrame:
        """First reported value among several tags for the same item, with the tag's name."""
        values = pd.concat([tags[name] for name in names], axis=1)
        used = values.notna().idxmax(axis=1).where(values.notna().any(axis=1))
        return pd.DataFrame({"debt": values.bfill(axis=1).iloc[:, 0], "tags": used})

    long, short = first(LONG_DEBT), first(SHORT_DEBT)
    parts = pd.concat([long["debt"], short["debt"]], axis=1).sum(axis=1, min_count=1).to_frame("debt")
    parts["tags"] = pd.concat([long["tags"], short["tags"]], axis=1).fillna("").agg("+".join, axis=1)
    return first(TOTAL_DEBT).combine_first(parts)


def stock_return(ticker: str) -> float | None:
    """Total return over the study window, or None (logged) when the stock has no full history."""
    try:
        series = sources.prices(ticker, FIRST, LAST)
    except ValueError as error:
        LOG.warning("Left out: %s", error)
        return None
    return series.iloc[-1] / series.iloc[0] - 1


def screen() -> tuple[pd.DataFrame, dict]:
    """Test the two balance sheet reasons on every June 2024 S&P 500 member."""
    table = sources.members().set_index("cik")
    table["equity"] = sources.frame("StockholdersEquity", NOW)
    table["debt"], table["debt_year_ago"] = debt(NOW)["debt"], debt(YEAR_AGO)["debt"]
    with ThreadPoolExecutor(max_workers=8) as pool:
        table["total_return"] = list(pool.map(stock_return, table["ticker"]))
    priced = table.dropna(subset=["total_return"])
    single = priced[~priced.index.duplicated()]
    usable = (
        single.dropna(subset=["equity", "debt", "debt_year_ago"])
        .query("equity > 0 and debt >= 0 and debt_year_ago > 0")
        .copy()
    )
    usable["debt_to_equity"] = usable["debt"] / usable["equity"]
    usable["debt_falling"] = usable["debt"] < usable["debt_year_ago"]
    usable["low_debt_to_equity"] = usable["debt_to_equity"] < usable["debt_to_equity"].median()
    usable["both"] = usable["debt_falling"] & usable["low_debt_to_equity"]
    tests = {}
    for rule in ("debt_falling", "low_debt_to_equity", "both"):
        tests[rule] = compare_groups(
            usable.loc[usable[rule], "total_return"], usable.loc[~usable[rule], "total_return"]
        )
    ranks = priced["total_return"].rank(ascending=False)
    panw = priced.index[priced["ticker"] == "PANW"][0]
    summary = {
        "members": len(table),
        "priced": len(priced),
        "with_balance_sheet": len(usable),
        "panw_rank": int(ranks[panw]),
        "panw_meets_both": bool(usable.loc[panw, "both"]),
        "median_return": priced["total_return"].median(),
        "tests": tests,
    }
    return usable.sort_values("total_return", ascending=False), summary


def main() -> None:
    """Compute every result and write it to disk."""
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    closes = pd.concat([sources.prices(t, FIRST, LAST) for t in FUNDS], axis=1).dropna()
    returns = closes.pct_change().dropna()
    inputs = json.loads((ROOT / "data/company_inputs.json").read_text())
    points = [{**inputs[day], "price": closes["PANW"][day]} for day in (FIRST, "2026-04-30", LAST)]
    usable, summary = screen()
    results = {
        "window": [FIRST, LAST],
        "performance": {t: performance(closes[t], closes["BIL"]) for t in FUNDS if t != "BIL"},
        "alpha": {b: alpha(returns["PANW"], returns[b], returns["BIL"]) for b in ("SPY", "CIBR")},
        "attribution": {
            "first_22_months": attribution(points[0], points[1]),
            "last_8_months": attribution(points[1], points[2]),
            "whole_period": attribution(points[0], points[2]),
        },
        "screen": summary,
    }
    (ROOT / "results/results.json").write_text(json.dumps(results, indent=2, default=float) + "\n")
    usable.round(4).to_csv(ROOT / "results/screen.csv")
    charts.growth(closes, ROOT / "results/growth.png")
    charts.phases(results["attribution"], ROOT / "results/phases.png")
    LOG.info("Wrote results for %s to %s", FIRST, LAST)


if __name__ == "__main__":
    main()
