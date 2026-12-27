# Finsight: research notes

Detailed results, scope and next steps. The overview is in the [README](../README.md).

## 🔮 Future Improvements

1. **Cumulative Abnormal Return (CAR)** — compare stock return vs NIFTY 50 benchmark return around each event window to isolate true event-driven alpha
2. **Real-time news API** — replace manual CSV events with live NewsAPI / Google News RSS for auto event detection
3. **Expand stock universe** — cover all 50 Nifty stocks with sector-wise event impact grouping
4. **Multi-event comparison** — overlay multiple events on a single chart to compare impact magnitudes side-by-side
5. **Streamlit Cloud deployment** — make the dashboard publicly accessible with a shareable URL
6. **Statistical significance testing** — t-tests on event-window returns to confirm significance vs random noise
