"""Test the three reasons on S&P 500 members every year from 2011 to 2025. The rules are in DESIGN.md."""

import json
import logging
from concurrent.futures import ThreadPoolExecutor

import pandas as pd
from statsmodels.stats.power import TTestPower

from casestudy import charts, sources
from casestudy.metrics import mean_gap, yearly_gaps
from casestudy.run import ROOT, debt

LOG = logging.getLogger("casestudy")
YEARS = range(2011, 2026)
BAR = 0.05 / 4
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
    current, previous = debt(now + "I"), debt(before + "I")
    items = {
        "equity": sources.frame("StockholdersEquity", now + "I"),
        "debt": current["debt"],
        "debt_tags": current["tags"],
        "debt_year_ago": previous["debt"],
        "debt_tags_year_ago": previous["tags"],
        "income": sources.frame("NetIncomeLoss", now),
        "income_year_ago": sources.frame("NetIncomeLoss", before),
        "equity_filed": sources.filing_years("StockholdersEquity", now + "I"),
        "income_filed": sources.filing_years("NetIncomeLoss", now),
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


def eligible(table: pd.DataFrame) -> pd.DataFrame:
    """Rows with a return, a sector and usable filings: positive equity, no negative debt, debt a year earlier."""
    needed = ["next_return", "sector", "equity", "debt", "debt_year_ago", "income", "income_year_ago"]
    return table.dropna(subset=needed).query("equity > 0 and debt >= 0 and debt_year_ago > 0")


def add_signals(usable: pd.DataFrame) -> pd.DataFrame:
    """Mark which signals each company meets, and its return against its sector that year."""
    usable = usable.copy()
    ratio = usable["debt"] / usable["equity"]
    usable["debt_falling"] = usable["debt"] < usable["debt_year_ago"]
    usable["low_debt_to_equity"] = ratio < ratio.groupby(usable["year"]).transform("median")
    usable["earnings_rising"] = usable["income"] > usable["income_year_ago"]
    usable["all_three"] = usable[SIGNALS[:3]].all(axis=1)
    peers = usable.groupby(["year", "sector"])["next_return"].transform("mean")
    usable["next_return_vs_sector"] = usable["next_return"] - peers
    return usable


def variants(table: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """The sample under other reasonable choices, each with signals marked again."""
    usable = eligible(table)
    returns = usable.groupby("year")["next_return"]
    capped = usable["next_return"].clip(
        returns.transform(lambda r: r.quantile(0.01)), returns.transform(lambda r: r.quantile(0.99))
    )
    unreported = table.fillna({"debt": 0.0, "debt_year_ago": 0.0}).query("equity > 0 and debt >= 0")
    scored = ["next_return", "sector", "income", "income_year_ago"]
    samples = {
        "without_2025": usable[usable["year"] != 2025],
        "extreme_returns_capped": usable.assign(next_return=capped),
        "missing_debt_is_zero": unreported.dropna(subset=scored),
        "same_debt_tags": usable[usable["debt_tags"] == usable["debt_tags_year_ago"]],
    }
    return {name: add_signals(sample) for name, sample in samples.items()}


def fill_missing(table: pd.DataFrame, met: float, rest: float) -> pd.DataFrame:
    """Give companies without prices their year's average return plus a shift for those that met the reasons or not."""
    average = table.groupby("year")["next_return"].transform("mean")
    shift = table["all_three"].map({True: met, False: rest})
    return table.assign(next_return=table["next_return"].fillna(average + shift))


def missing_check(table: pd.DataFrame) -> dict:
    """How the all-three result changes under different returns for companies that have filings but no prices."""
    priced = table["next_return"].notna()
    everyone = add_signals(eligible(table.assign(next_return=table["next_return"].fillna(0.0))))
    everyone["next_return"] = everyone["next_return"].where(priced)

    def result(met: float, rest: float) -> dict:
        return mean_gap(yearly_gaps(fill_missing(everyone, met, rest), "all_three", "next_return"))

    lead = next(points for points in range(1, 101) if result(points / 200, -points / 200)["p_value"] < BAR)
    without = everyone["next_return"].isna()
    return {
        "missing": int(without.sum()),
        "missing_share_meeting_all_three": everyone.loc[without, "all_three"].mean(),
        "priced_share_meeting_all_three": everyone.loc[~without, "all_three"].mean(),
        "same_shift_for_all": {str(shift): result(shift, shift) for shift in (-0.5, -0.3, 0.0, 0.3, 0.5)},
        "lead_needed_to_be_significant": lead / 100,
    }


def main() -> None:
    """Run both tests from DESIGN.md and write them to results/."""
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(message)s")
    table = panel()
    usable = add_signals(eligible(table))
    results, by_year = {}, {}
    for outcome in ("next_return", "next_return_vs_sector"):
        gaps = {signal: yearly_gaps(usable, signal, outcome) for signal in SIGNALS}
        results[outcome] = {signal: mean_gap(gap) for signal, gap in gaps.items()}
        by_year[outcome] = pd.DataFrame(gaps)
    results["median_check"] = {
        signal: mean_gap(yearly_gaps(usable, signal, "next_return", "median")) for signal in SIGNALS
    }
    results["robustness"] = {
        name: {"company_years": len(sample)}
        | {signal: mean_gap(yearly_gaps(sample, signal, "next_return")) for signal in SIGNALS}
        for name, sample in variants(table).items()
    }
    gaps = yearly_gaps(usable, "all_three", "next_return")
    effect = TTestPower().solve_power(nobs=len(gaps), alpha=BAR, power=0.8)
    results["gap_found_80_percent_of_the_time"] = effect * gaps.std()
    results["filed_in_a_later_year"] = {
        item: (usable[f"{item}_filed"] > usable["year"]).mean() for item in ("equity", "income")
    }
    results["unused"] = {
        "price_but_no_usable_filing": int(table["next_return"].notna().sum()) - len(usable),
        "no_price": int(table["next_return"].isna().sum()),
    }
    results["missing_check"] = missing_check(table)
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
    usable.drop(columns=["price_ticker", "equity_filed", "income_filed"]).round(4).to_csv(
        ROOT / "results/multiyear_panel.csv", index=False
    )


if __name__ == "__main__":
    main()
