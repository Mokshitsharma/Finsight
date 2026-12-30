"""Does the test cry wolf? On random days without a known event, about 5% should look significant.

python -m scripts.check_method
"""

import numpy as np

from src.data import INDEX, STOCKS, load_events, read_snapshot
from src.event_study import ESTIMATION, GAP, SIDE, measure, table

prices, events = read_snapshot(), load_events()
rng = np.random.default_rng(42)
sessions = prices.index[ESTIMATION + GAP + 1 : -SIDE - 2]
far = [d for d in sessions if (abs(events["date"] - d).dt.days > 10).all()]
days = rng.choice(np.array(far), 200, replace=False)
for window in ((0, 0), (0, 1), (-1, 1), (0, 5)):
    placebo = np.mean([measure(prices, t, INDEX, d, window).significant for t in STOCKS.values() for d in days])
    real = np.mean([table(prices, events, t, INDEX, window)["significant"].mean() for t in STOCKS.values()])
    print(f"window {window}: random days {placebo:.1%} significant, event days {real:.1%}")
