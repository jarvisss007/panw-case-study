"""The two charts in the paper."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.dates as dates
import matplotlib.pyplot as plt
import pandas as pd

LINES = {"SPY": ("S&P 500 fund", "#00b894"), "CIBR": ("Cybersecurity fund", "#f47230"), "PANW": ("PANW", "#257de0")}
STYLE = {
    "font.family": ["Arial", "DejaVu Sans"],
    "font.size": 9,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.spines.left": False,
    "axes.edgecolor": "#cccccc",
    "xtick.color": "#666666",
    "ytick.color": "#666666",
    "ytick.major.size": 0,
}


def growth(closes: pd.DataFrame, path: Path) -> None:
    """Value of $100,000 in PANW, a cybersecurity fund and an S&P 500 fund."""
    with plt.rc_context(STYLE):
        figure, axis = plt.subplots(figsize=(6.5, 2.9))
        values = closes / closes.iloc[0] * 100
        values.index = pd.to_datetime(values.index)
        for ticker, (name, color) in LINES.items():
            end = values[ticker].iloc[-1]
            axis.plot(values.index, values[ticker], color=color, lw=2, label=name)
            label = f"{name}\n${end:.0f}K"
            axis.annotate(label, (values.index[-1], end), xytext=(6, -6), textcoords="offset points", color="#191919")
        axis.set_yticks([100, 200, 300], ["$100K", "$200K", "$300K"])
        axis.grid(axis="y", color="#e6e6e6", lw=0.7)
        axis.xaxis.set_major_locator(dates.MonthLocator(bymonth=(1, 7)))
        axis.xaxis.set_major_formatter(dates.DateFormatter("%b %Y"))
        axis.set_xlim(values.index[0], values.index[-1] + pd.Timedelta(days=130))
        axis.legend(frameon=False, loc="upper left")
        figure.tight_layout(pad=0.4)
        figure.savefig(path, dpi=200)
        plt.close(figure)


def phases(attribution: dict, path: Path) -> None:
    """Business growth against change in valuation, before and after April 30, 2026."""
    periods = [("First 22 months", attribution["first_22_months"]), ("Last 8 months", attribution["last_8_months"])]
    parts = [
        ("sales_per_share", "Sales per share (the business)", "#257de0", 0.17),
        ("multiple", "Price per dollar of sales (the market)", "#f47230", -0.17),
    ]
    with plt.rc_context(STYLE):
        figure, axis = plt.subplots(figsize=(6.5, 2.1))
        for key, name, color, shift in parts:
            values = [period[key] * 100 for _, period in periods]
            axis.barh([1 + shift, shift], values, height=0.28, color=color, label=name)
            for row, value in zip([1 + shift, shift], values):
                side, gap = ("left", 5) if value > 0 else ("right", -5)
                spot = {"xytext": (gap, 0), "textcoords": "offset points", "va": "center", "ha": side}
                axis.annotate(f"{value:+.0f}%", (value, row), color="#191919", **spot)
        axis.set_yticks([1, 0], [f"{name}\nStock {period['price']:+.0%}" for name, period in periods], color="#191919")
        axis.axvline(0, color="#999999", lw=0.8)
        axis.set_xlim(-45, 200)
        axis.set_xticks([])
        axis.spines["bottom"].set_visible(False)
        axis.legend(frameon=False, loc="upper right")
        figure.tight_layout(pad=0.4)
        figure.savefig(path, dpi=200)
        plt.close(figure)


def yearly(gaps: pd.Series, path: Path) -> None:
    """Return gap each year between companies that met all three reasons and those that did not."""
    with plt.rc_context(STYLE):
        figure, axis = plt.subplots(figsize=(6.5, 2.5))
        values = gaps * 100
        colors = ["#257de0" if value > 0 else "#f47230" for value in values]
        axis.bar(values.index, values, width=0.62, color=colors)
        for year, value in values.items():
            side, shift = ("bottom", 3) if value > 0 else ("top", -3)
            spot = {"xytext": (0, shift), "textcoords": "offset points", "ha": "center", "va": side}
            axis.annotate(f"{value:+.1f}", (year, value), color="#191919", fontsize=8.5, **spot)
        axis.axhline(0, color="#999999", lw=0.8)
        axis.set_xticks(list(values.index), [str(year) for year in values.index])
        axis.tick_params(axis="x", length=0, pad=10)
        axis.set_yticks([])
        axis.margins(y=0.18)
        axis.spines["bottom"].set_visible(False)
        figure.tight_layout(pad=0.4)
        figure.savefig(path, dpi=200)
        plt.close(figure)
