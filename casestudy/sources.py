"""Read-only downloads: Yahoo Finance prices, SEC balance sheet data and the June 2024 S&P 500 list."""

import hashlib
import io
import json
import logging
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

LOG = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "cache"
TICKERS = ROOT / "data/sec_tickers_2026-12-30.csv"
REVISIONS = ROOT / "data/index_revisions.json"
AGENT = {"User-Agent": "Mozilla/5.0 (research script)"}
MEMBERS_URL = "https://en.wikipedia.org/w/index.php?oldid=1231032496"
FRAME_URL = "https://data.sec.gov/api/xbrl/frames/us-gaap/{tag}/USD/{period}.json"
PRICE_URL = (
    "https://query1.finance.yahoo.com/v8/finance/chart/{ticker}"
    "?period1={start}&period2={end}&interval=1d&events=div%2Csplits"
)


def download(url: str) -> bytes:
    """Body of a GET request, retried twice on a network error."""
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=AGENT), timeout=30) as response:
                return response.read()
        except urllib.error.HTTPError as error:
            if error.code != 429 or attempt == 2:
                raise
            LOG.warning("Rate limited, retrying: %s", url)
        except urllib.error.URLError as error:
            if attempt == 2:
                raise
            LOG.warning("Retrying after %s: %s", error, url)
        time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"No response from {url}")


def cached(url: str) -> bytes:
    """Body of a GET request, kept in cache/ so that a rerun uses the same data. Delete cache/ to refresh."""
    path = CACHE / hashlib.sha256(url.encode()).hexdigest()
    if not path.exists():
        body = download(url)
        CACHE.mkdir(exist_ok=True)
        path.write_bytes(body)
    return path.read_bytes()


def prices(ticker: str, first: str, last: str) -> pd.Series:
    """Dividend- and split-adjusted closes from first to last. Raises ValueError when either end is missing."""
    start = int(datetime.fromisoformat(first).replace(tzinfo=timezone.utc).timestamp())
    end = int(datetime.fromisoformat(last).replace(tzinfo=timezone.utc).timestamp()) + 86400
    try:
        chart = json.loads(download(PRICE_URL.format(ticker=ticker, start=start, end=end)))["chart"]["result"][0]
        days = pd.to_datetime(chart["timestamp"], unit="s").strftime("%Y-%m-%d")
    except (KeyError, urllib.error.HTTPError) as error:
        raise ValueError(f"{ticker}: no price history ({error})") from error
    series = pd.Series(chart["indicators"]["adjclose"][0]["adjclose"], index=days, name=ticker).dropna()
    if series.empty or series.index[0] != first or series.index[-1] != last:
        raise ValueError(f"{ticker}: history does not run from {first} to {last}")
    return series


def members() -> pd.DataFrame:
    """S&P 500 members on June 26, 2024, with sector, in Yahoo's ticker spelling."""
    table = pd.read_html(io.StringIO(download(MEMBERS_URL).decode("utf-8")))[0]
    table["ticker"] = table["Symbol"].str.replace(".", "-", regex=False)
    return table.rename(columns={"GICS Sector": "sector", "CIK": "cik"})[["ticker", "sector", "cik"]]


def frame_rows(tag: str, period: str) -> list[dict]:
    """One reported item for every SEC filer in a period, as the SEC lists it. Empty when it has none."""
    try:
        return json.loads(cached(FRAME_URL.format(tag=tag, period=period)))["data"]
    except urllib.error.HTTPError as error:
        if error.code != 404:
            raise
        LOG.warning("SEC has no data for %s in %s", tag, period)
        return []


def frame(tag: str, period: str) -> pd.Series:
    """One reported item for every SEC filer in a period, indexed by company number (CIK)."""
    return pd.Series({row["cik"]: row["val"] for row in frame_rows(tag, period)}, name=tag, dtype=float)


def filing_years(tag: str, period: str) -> pd.Series:
    """Year of the filing each value was taken from, read from the SEC accession number."""
    return pd.Series(
        {row["cik"]: 2000 + int(row["accn"].split("-")[1]) for row in frame_rows(tag, period)}, dtype=float
    )


def members_in(year: int) -> pd.DataFrame:
    """S&P 500 members at the end of June, with sector and, from 2014, company number (CIK)."""
    revision = json.loads(REVISIONS.read_text())[str(year)]
    page = cached(f"https://en.wikipedia.org/w/index.php?oldid={revision}").decode("utf-8")
    table = max(pd.read_html(io.StringIO(page)), key=len).rename(
        columns={"Ticker symbol": "ticker", "Symbol": "ticker", "GICS Sector": "sector", "CIK": "cik"}
    )
    table["ticker"] = table["ticker"].str.replace(".", "-", regex=False)
    return table.reindex(columns=["ticker", "sector", "cik"]).assign(year=year)


def current_tickers() -> pd.DataFrame:
    """Company number and common stock ticker for every SEC filer, as of December 30, 2026."""
    table = pd.read_csv(TICKERS, keep_default_na=False)
    return table[~table["ticker"].str.contains("-P")]


def june_closes(ticker: str, first: int, last: int) -> pd.Series:
    """Adjusted close on the last trading day of June, by year. Empty when Yahoo has no history."""
    start = int(datetime(first, 6, 1, tzinfo=timezone.utc).timestamp())
    end = int(datetime(last, 7, 1, tzinfo=timezone.utc).timestamp())
    try:
        chart = json.loads(cached(PRICE_URL.format(ticker=ticker, start=start, end=end)))["chart"]["result"][0]
        days = pd.to_datetime(chart["timestamp"], unit="s")
    except (KeyError, urllib.error.HTTPError) as error:
        LOG.info("%s: no price history (%s)", ticker, error)
        return pd.Series(dtype=float)
    closes = pd.Series(chart["indicators"]["adjclose"][0]["adjclose"], index=days, dtype=float).dropna()
    closes = closes[(closes.index.month == 6) & (closes.index.day >= 24)]
    return closes.groupby(closes.index.year).last()
