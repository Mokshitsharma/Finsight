"""Refreshes the saved copy of the prices: python -m scripts.update_prices"""

from src.data import SNAPSHOT, download

closes = download()
closes.to_csv(SNAPSHOT)
print(f"{len(closes)} sessions, {closes.index[0]:%d %b %Y} to {closes.index[-1]:%d %b %Y}")
