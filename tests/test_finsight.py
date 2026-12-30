import io
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from src import data, event_study, fundamentals

DAYS = pd.bdate_range("2024-01-01", periods=300)


def synthetic(shock: float = 0.0, at: int = 200, beta: float = 1.5, seed: int = 1) -> pd.DataFrame:
    """A stock that follows the index with a known beta, plus one shock."""
    rng = np.random.default_rng(seed)
    market = rng.normal(0, 0.01, 300)
    stock = 0.0002 + beta * market + rng.normal(0, 0.005, 300)
    stock[at] += shock
    return pd.DataFrame({"S": 100 * np.cumprod(1 + stock), "M": 100 * np.cumprod(1 + market)}, index=DAYS)


def test_a_known_shock_is_measured_and_significant():
    impact = event_study.measure(synthetic(0.05), "S", "M", DAYS[200], (0, 0))
    assert impact.abnormal_return == pytest.approx(0.05, abs=0.015)
    assert impact.beta == pytest.approx(1.5, abs=0.15)
    assert impact.significant


def test_a_market_crash_alone_is_not_the_stocks_own_reaction():
    prices = synthetic()
    returns = prices.pct_change().fillna(0)
    returns.iloc[200] += [-0.15, -0.10]  # beta 1.5
    impact = event_study.measure((1 + returns).cumprod(), "S", "M", DAYS[200], (0, 0))
    assert impact.day_return < -0.10
    assert abs(impact.abnormal_return) < 0.02


def test_false_alarms_stay_near_five_percent():
    hits = [event_study.measure(synthetic(seed=s), "S", "M", DAYS[200], (0, 1)).significant for s in range(300)]
    assert 0.02 < np.mean(hits) < 0.09


def test_window_returns_do_not_include_the_event_day():
    prices = synthetic(0.2)
    impact = event_study.measure(prices, "S", "M", DAYS[200])
    assert impact.pre_return == pytest.approx(prices["S"].iloc[199] / prices["S"].iloc[194] - 1)
    assert impact.post_return == pytest.approx(prices["S"].iloc[205] / prices["S"].iloc[200] - 1)


def test_an_event_on_a_holiday_uses_the_next_session_and_far_ones_are_skipped():
    saturday = DAYS[200] + pd.offsets.Week(weekday=5)
    assert event_study.measure(synthetic(), "S", "M", saturday).session == saturday + pd.Timedelta(days=2)
    for date in (DAYS[50], DAYS[298], "2030-01-01"):
        assert event_study.measure(synthetic(), "S", "M", date) is None


def test_every_bundled_event_is_measured_for_every_stock():
    prices, events = data.read_snapshot(), data.load_events()
    assert set(prices) == {data.INDEX, *data.STOCKS.values()}
    for ticker in data.STOCKS.values():
        results = event_study.table(prices, events, ticker, data.INDEX)
        assert len(results) == len(events)
        assert (results["session"] == results["date"]).all()  # each date is a real trading session
        assert np.isfinite(results[["car", "p_value", "volatility_ratio"]]).all().all()


def test_known_history():
    prices = data.read_snapshot()
    election = event_study.measure(prices, "SBIN.NS", data.INDEX, "2024-06-04")
    assert election.market_return == pytest.approx(-0.0593, abs=0.002)
    assert election.day_return < -0.10


def test_own_events_file():
    events = data.load_events(io.StringIO("date,event\n2024-06-04,Results\n"))
    assert events.loc[0, "event_type"] == "Other"
    with pytest.raises(ValueError, match="columns"):
        data.load_events(io.StringIO("day,what\n1,2\n"))
    with pytest.raises(ValueError, match="YYYY-MM-DD"):
        data.load_events(io.StringIO("date,event\nsoon,x\n"))


def test_saved_prices_are_used_when_yahoo_fails(monkeypatch):
    monkeypatch.setattr(data, "download", lambda: 1 / 0)
    prices, live = data.load_prices()
    assert not live and len(prices) > 1000


@pytest.mark.parametrize("pe, eps, roe, expected", [
    (20, 50, 0.2, "Buy"), (30, 50, 0.12, "Hold"), (60, 50, 0.2, "Caution"), (None, -3, 0.1, "Caution"), (None, None, None, "No data")])
def test_signal(pe, eps, roe, expected):
    assert fundamentals.signal({"PE": pe, "EPS": eps, "ROE": roe}) == expected


def test_app_runs_offline(monkeypatch):
    monkeypatch.setattr(data, "download", lambda: 1 / 0)
    monkeypatch.setattr(fundamentals, "fetch", lambda ticker: {"PE": None, "EPS": None, "ROE": None})
    app = AppTest.from_file(str(Path(__file__).parents[1] / "app.py"), default_timeout=60).run()
    app.radio[0].set_value("Infosys").run()
    assert not app.exception
    assert [m.label for m in app.metric][4] == "Events with a significant reaction"
