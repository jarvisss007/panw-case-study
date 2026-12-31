"""Read-only downloads: Yahoo Finance prices, SEC balance sheet data and the June 2024 S&P 500 list."""

import io
import json
import logging
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone

import pandas as pd

LOG = logging.getLogger(__name__)
AGENT = {"User-Agent": "Mozilla/5.0 (research script)"}
MEMBERS_URL = "https://en.wikipedia.org/w/index.php?oldid=1231032496"
TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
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
        time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"No response from {url}")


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


def frame(tag: str, period: str) -> pd.Series:
    """One balance sheet item for every SEC filer at a quarter end, indexed by company number (CIK)."""
    try:
        rows = json.loads(download(FRAME_URL.format(tag=tag, period=period)))["data"]
    except urllib.error.HTTPError as error:
        if error.code != 404:
            raise
        LOG.warning("SEC has no data for %s in %s", tag, period)
        return pd.Series(dtype=float, name=tag)
    return pd.Series({row["cik"]: row["val"] for row in rows}, name=tag, dtype=float)
