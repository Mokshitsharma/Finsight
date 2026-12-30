# Finsight: research notes

Detailed results, scope and next steps. The overview is in the [README](../README.md).

## Method check (30 December 2026)

Measured with `python -m scripts.check_method` (seed 42) on saved prices from 1 June 2018 to 30 December 2026: 200 random
days at least 10 days away from any listed event, and 17 events, for 10 stocks. The table is in the README. The random-day
rate is a little above the ideal 5%, because daily returns have fatter tails than the test assumes.

## Limits

- The 17 events were chosen by hand and affect the whole market, so the 10 stocks react on the same days. The event-day
  rates describe these events; they are not a general law.
- Events close together (for example 1 and 7 February 2025) share part of their windows.
- With 17 events per stock, about one can look significant by chance.
- VADER reads general English, not financial news.

## Next steps

Company events such as quarterly results, a sector benchmark, and a rank test that does not assume normal returns.
