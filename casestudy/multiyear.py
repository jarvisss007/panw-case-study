"""Test the three reasons on S&P 500 members every year from 2011 to 2025. The rules are in DESIGN.md."""

import json
import logging
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

from casestudy import charts, sources
from casestudy.metrics import mean_gap, yearly_gaps
from casestudy.run import ROOT, total_debt

LOG = logging.getLogger("casestudy")
YEARS = range(2011, 2026)
SIGNALS = ["debt_falling", "low_debt_to_equity", "earnings_rising", "all_three"]


def companies() -> pd.DataFrame:
    """One row per member company and year, with its CIK and the ticker it trades under today."""
    table = pd.concat([sources.members_in(year) for year in YEARS], ignore_index=True)
    today = sources.current_tickers()
    known = table.dropna(subset=["cik"]).drop_duplicates("ticker", keep="first").set_index("ticker")["cik"]
    listed = today.drop_duplicates("ticker").set_index("ticker")["cik"]
    table["cik"] = table["cik"].fillna(table["ticker"].map(known)).fillna(table["ticker"].map(listed))
    pairs = set(zip(today["cik"], today["ticker"]))
    first = today.drop_duplicates("cik").set_index("cik")["ticker"]
    renamed = table["cik"].map(first).fillna(table["ticker"])
    same = [pair in pairs for pair in zip(table["cik"], table["ticker"])]
    table["price_ticker"] = table["ticker"].where(same, renamed)
    unknown = table["cik"].isna()
    return table[unknown | ~table.duplicated(["year", "cik"])].reset_index(drop=True)


def signals(year: int) -> pd.DataFrame:
    """Balance sheet and earnings items for every SEC filer, for the quarter ending near March 31."""
    now, before = f"CY{year}Q1", f"CY{year - 1}Q1"
    items = {
        "equity": sources.frame("StockholdersEquity", now + "I"),
        "debt": total_debt(now + "I"),
        "debt_year_ago": total_debt(before + "I"),
        "income": sources.frame("NetIncomeLoss", now),
        "income_year_ago": sources.frame("NetIncomeLoss", before),
    }
    return pd.DataFrame(items).rename_axis("cik").reset_index().assign(year=year)


def panel() -> pd.DataFrame:
    """Signals and next-12-month return for every member company and year."""
    table = companies()
    tickers = sorted(table["price_ticker"].unique())
    with ThreadPoolExecutor(max_workers=8) as pool:
        closes = dict(zip(tickers, pool.map(lambda t: sources.june_closes(t, 2011, 2026), tickers)))
    with ThreadPoolExecutor(max_workers=4) as pool:
        filings = pd.concat(pool.map(signals, YEARS))
    start = [closes[t].get(y) for t, y in zip(table["price_ticker"], table["year"])]
    end = [closes[t].get(y + 1) for t, y in zip(table["price_ticker"], table["year"])]
    table["next_return"] = pd.Series(end, dtype=float) / pd.Series(start, dtype=float) - 1
    for row in pd.read_csv(ROOT / "data/excluded_prices.csv").itertuples():
        wrong = (table["ticker"] == row.ticker) & table["year"].between(row.first_year, row.last_year)
        table.loc[wrong, "next_return"] = None
    return table.merge(filings, on=["cik", "year"], how="left")


def add_signals(table: pd.DataFrame) -> pd.DataFrame:
    """Keep rows with complete data and mark which signals each company meets."""
    usable = table.dropna().query("equity > 0 and debt_year_ago > 0").copy()
    ratio = usable["debt"] / usable["equity"]
    usable["debt_falling"] = usable["debt"] < usable["debt_year_ago"]
    usable["low_debt_to_equity"] = ratio < ratio.groupby(usable["year"]).transform("median")
    usable["earnings_rising"] = usable["income"] > usable["income_year_ago"]
    usable["all_three"] = usable[SIGNALS[:3]].all(axis=1)
    peers = usable.groupby(["year", "sector"])["next_return"].transform("mean")
    usable["next_return_vs_sector"] = usable["next_return"] - peers
    return usable


def main() -> None:
    """Run both tests from DESIGN.md and write them to results/."""
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(message)s")
    table = panel()
    usable = add_signals(table)
    results, by_year = {}, {}
    for outcome in ("next_return", "next_return_vs_sector"):
        gaps = {signal: yearly_gaps(usable, signal, outcome) for signal in SIGNALS}
        results[outcome] = {signal: mean_gap(gap) for signal, gap in gaps.items()}
        by_year[outcome] = pd.DataFrame(gaps)
    results["median_check"] = {
        signal: mean_gap(yearly_gaps(usable, signal, "next_return", "median")) for signal in SIGNALS
    }
    grouped = table.groupby("year")
    coverage = pd.DataFrame(
        {
            "members": grouped.size(),
            "with_price": grouped["next_return"].count(),
            "usable": usable.groupby("year").size(),
            "meets_all_three": usable.groupby("year")["all_three"].sum(),
        }
    )
    results["company_years"] = len(usable)
    results["coverage"] = coverage.to_dict("index")
    (ROOT / "results/multiyear.json").write_text(json.dumps(results, indent=2, default=float) + "\n")
    by_year["next_return"].round(4).to_csv(ROOT / "results/multiyear_gaps.csv")
    charts.yearly(by_year["next_return"]["all_three"], ROOT / "results/multiyear.png")
    usable.drop(columns=["price_ticker"]).round(4).to_csv(ROOT / "results/multiyear_panel.csv", index=False)


if __name__ == "__main__":
    main()
