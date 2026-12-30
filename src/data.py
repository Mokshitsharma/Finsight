"""Prices and events. Live prices come from Yahoo Finance; a saved copy is used when it does not answer."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).parents[1]
SNAPSHOT = ROOT / "data" / "prices.csv"
EVENTS = ROOT / "data" / "events" / "market_events.csv"
START = "2018-06-01"
INDEX = "^NSEI"
STOCKS = {
    "Reliance": "RELIANCE.NS", "TCS": "TCS.NS", "HDFC Bank": "HDFCBANK.NS", "Infosys": "INFY.NS",
    "ICICI Bank": "ICICIBANK.NS", "State Bank of India": "SBIN.NS", "Bharti Airtel": "BHARTIARTL.NS",
    "ITC": "ITC.NS", "Larsen & Toubro": "LT.NS", "Hindustan Unilever": "HINDUNILVR.NS",
}


def read_snapshot() -> pd.DataFrame:
    return pd.read_csv(SNAPSHOT, index_col="date", parse_dates=True)


def download() -> pd.DataFrame:
    """Adjusted daily closes: one column per ticker."""
    import yfinance as yf

    closes = yf.download([INDEX, *STOCKS.values()], start=START, auto_adjust=True, progress=False)["Close"]
    closes = closes.dropna(subset=[INDEX]).round(2)
    if len(closes) < 500 or closes.isna().all().any():
        raise RuntimeError("Yahoo Finance sent incomplete prices")
    closes.index = closes.index.tz_localize(None).rename("date")
    return closes


def load_prices() -> tuple[pd.DataFrame, bool]:
    """Prices, and whether they are live."""
    try:
        return download(), True
    except Exception:
        return read_snapshot(), False


def load_events(source=EVENTS) -> pd.DataFrame:
    """date is the first Indian session that could react to the news."""
    events = pd.read_csv(source)
    missing = {"date", "event"} - set(events)
    if missing:
        raise ValueError(f"The events file needs these columns: {', '.join(sorted(missing))}")
    events["date"] = pd.to_datetime(events["date"], errors="coerce")
    if events["date"].isna().any():
        raise ValueError("Write every date as YYYY-MM-DD.")
    for column, default in (("event_type", "Other"), ("description", ""), ("impact", "Medium")):
        events[column] = events[column].fillna(default) if column in events else default
    return events.sort_values("date").reset_index(drop=True)
