"""Event study with the market model.

The stock's normal behaviour is learned from the 120 sessions before the event: return = alpha + beta * NIFTY return.
The abnormal return is what is left after the market's own move, so a stock that only falls with everything else
shows an abnormal return near zero.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np
import pandas as pd
from scipy import stats
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

ESTIMATION = 120  # sessions used to learn the normal behaviour
GAP = 10  # sessions between them and the event, so that early rumours do not leak in
SIDE = 5  # sessions before and after

_sentiment = SentimentIntensityAnalyzer()


@dataclass
class Impact:
    session: pd.Timestamp
    day_return: float
    market_return: float
    abnormal_return: float
    pre_return: float
    post_return: float
    car: float
    p_value: float
    beta: float
    volatility_ratio: float

    @property
    def significant(self) -> bool:
        return self.p_value < 0.05


def _car(stock: np.ndarray, market: np.ndarray, at: int, window: tuple[int, int]) -> tuple[float, float, float, float]:
    """Cumulative abnormal return, its p-value, the event-day abnormal return and beta."""
    x = market[at - GAP - ESTIMATION : at - GAP]
    y = stock[at - GAP - ESTIMATION : at - GAP]
    beta, alpha = np.polyfit(x, y, 1)
    residual = y - alpha - beta * x
    variance = residual @ residual / (ESTIMATION - 2)

    span = slice(at + window[0], at + window[1] + 1)
    xs = market[span]
    abnormal = stock[span] - alpha - beta * xs
    length = len(xs)
    # Variance of the sum, with the uncertainty of alpha and beta themselves
    spread = ((x - x.mean()) ** 2).sum()
    total = variance * (length + length**2 / ESTIMATION + (xs - x.mean()).sum() ** 2 / spread)
    car = abnormal.sum()
    p = 2 * stats.t.sf(abs(car) / np.sqrt(total), ESTIMATION - 2)
    return car, p, stock[at] - alpha - beta * market[at], beta


def measure(prices: pd.DataFrame, ticker: str, index: str, date, window: tuple[int, int] = (0, 1)) -> Impact | None:
    """The impact of one event, or None when there are not enough prices around it."""
    pair = prices[[ticker, index]].dropna()
    returns = pair.pct_change().iloc[1:]
    at = int(returns.index.searchsorted(pd.Timestamp(date)))
    if at < ESTIMATION + GAP or at + max(SIDE, window[1]) >= len(returns):
        return None
    if (returns.index[at] - pd.Timestamp(date)).days > 5:
        return None
    stock, market = returns[ticker].to_numpy(), returns[index].to_numpy()
    car, p, abnormal, beta = _car(stock, market, at, window)
    before, after = stock[at - SIDE : at], stock[at + 1 : at + 1 + SIDE]
    return Impact(
        session=returns.index[at], day_return=stock[at], market_return=market[at], abnormal_return=abnormal,
        pre_return=np.prod(1 + before) - 1, post_return=np.prod(1 + after) - 1, car=car, p_value=p, beta=beta,
        volatility_ratio=stock[at : at + 10].std(ddof=1) / stock[at - 10 : at].std(ddof=1),
    )


def sentiment(text: str) -> tuple[float, str]:
    score = _sentiment.polarity_scores(text)["compound"]
    return score, "Positive" if score >= 0.05 else "Negative" if score <= -0.05 else "Neutral"


def table(prices: pd.DataFrame, events: pd.DataFrame, ticker: str, index: str, window: tuple[int, int] = (0, 1)) -> pd.DataFrame:
    """One row per event that has enough prices around it."""
    rows = []
    for event in events.to_dict("records"):
        impact = measure(prices, ticker, index, event["date"], window)
        if impact:
            score, label = sentiment(f"{event['event']}. {event['description']}")
            rows.append({**event, **asdict(impact), "significant": impact.significant, "sentiment_score": score, "sentiment": label})
    return pd.DataFrame(rows)


def by_type(results: pd.DataFrame) -> pd.DataFrame:
    """Average abnormal return for each kind of event, with a t-test when there are three or more."""
    rows = []
    for kind, group in results.groupby("event_type"):
        p = stats.ttest_1samp(group["car"], 0).pvalue if len(group) >= 3 else np.nan
        rows.append({"event_type": kind, "events": len(group), "mean_car": group["car"].mean(), "p_value": p})
    return pd.DataFrame(rows).sort_values("mean_car", key=abs, ascending=False)


def explain(row: dict) -> str:
    """One sentence that a retail investor can read."""
    day, market, car = row["day_return"], row["market_return"], row["car"]
    move = f"{'Rose' if day >= 0 else 'Fell'} {abs(day):.1%} on the day while NIFTY {'rose' if market >= 0 else 'fell'} {abs(market):.1%}. "
    if not row["significant"]:
        return move + "After removing the market's move, the reaction is within the stock's normal ups and downs."
    return move + f"The stock's own reaction was {car:+.1%}, larger than its normal ups and downs."
