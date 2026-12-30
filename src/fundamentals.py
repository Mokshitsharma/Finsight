"""PE, EPS and ROE from Yahoo Finance, with a simple rule-of-thumb label."""

from __future__ import annotations


def fetch(ticker: str) -> dict:
    """Empty values when Yahoo Finance does not answer."""
    try:
        import yfinance as yf

        info = yf.Ticker(ticker).info
    except Exception:
        info = {}
    return {"PE": info.get("trailingPE"), "EPS": info.get("trailingEps"), "ROE": info.get("returnOnEquity")}


def signal(values: dict) -> str:
    pe, eps, roe = values["PE"], values["EPS"], values["ROE"]
    if eps is not None and eps <= 0:
        return "Caution"
    if None in (pe, eps, roe):
        return "No data"
    if pe < 25 and roe > 0.15:
        return "Buy"
    return "Hold" if pe < 40 and roe > 0.10 else "Caution"
