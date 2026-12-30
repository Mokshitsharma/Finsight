import plotly.graph_objects as go
import streamlit as st

from src import data, event_study, fundamentals

st.set_page_config(page_title="Finsight: stock event impact", page_icon="📰", layout="wide")
st.title("Finsight")
st.write("How much did an event really move a stock, once the market's own move is taken out?")


@st.cache_data(ttl=6 * 3600, show_spinner="Getting prices")
def prices():
    return data.load_prices()


@st.cache_data(ttl=24 * 3600, show_spinner=False)
def key_figures(ticker: str):
    return fundamentals.fetch(ticker)


closes, live = prices()
name = st.radio("Stock", list(data.STOCKS), horizontal=True)
ticker = data.STOCKS[name]
if not live:
    st.caption(f"Yahoo Finance did not answer. These are saved prices up to {closes.index[-1]:%d %b %Y}.")

WINDOWS = {"Event day": (0, 0), "Event day and the next": (0, 1), "Day before to day after": (-1, 1), "Event day and 5 more": (0, 5)}
with st.sidebar:
    window = WINDOWS[st.selectbox("Measure the reaction over", list(WINDOWS), index=1)]
    own = st.file_uploader("Your own events (CSV)", type="csv", help="Columns: date (YYYY-MM-DD), event, and optionally event_type, description, impact")
    st.caption("For learning only. This is not investment advice.")
try:
    events = data.load_events(own) if own else data.load_events()
except Exception as error:
    st.error(f"The events file could not be read. {error}")
    st.stop()

figures = key_figures(ticker)
label = {"Buy": "🟢 Buy", "Hold": "🟡 Hold", "Caution": "🔴 Caution", "No data": "No data"}[fundamentals.signal(figures)]
shown = [
    ("PE", f"{figures['PE']:.1f}" if figures["PE"] else "–"), ("EPS", f"₹{figures['EPS']:.1f}" if figures["EPS"] else "–"),
    ("ROE", f"{figures['ROE']:.1%}" if figures["ROE"] else "–"), ("Rule-of-thumb signal", label),
]
for column, (title, value) in zip(st.columns(4), shown):
    column.metric(title, value)

results = event_study.table(closes, events, ticker, data.INDEX, window)
if results.empty:
    st.info("None of these events has enough prices around it.")
    st.stop()

line = closes[ticker].dropna()
chart = go.Figure(go.Scatter(x=line.index, y=line, name=name, line={"width": 1.6}))
chart.add_scatter(
    x=results["session"], y=line.reindex(results["session"]), mode="markers", text=results["event"], name="Events",
    marker={"size": 11, "color": ["#16a34a" if c >= 0 else "#dc2626" for c in results["car"]], "symbol": ["circle" if s else "circle-open" for s in results["significant"]]},
    hovertemplate="%{text}<br>%{x|%d %b %Y}<extra></extra>",
)
chart.update_layout(title=f"{name}: price and events (filled = significant)", height=380, showlegend=False, margin={"l": 10, "r": 10, "t": 50, "b": 10})
st.plotly_chart(chart)

a, b = st.columns(2)
bars = go.Figure(go.Bar(
    x=results["car"] * 100, y=results["event"] + results["session"].dt.strftime(" (%Y)"), orientation="h",
    marker_color=["#16a34a" if c >= 0 else "#dc2626" for c in results["car"]], marker_opacity=[1 if s else 0.35 for s in results["significant"]],
))
bars.update_layout(title="The stock's own reaction, % (faint = could be chance)", height=460, margin={"l": 10, "r": 10, "t": 50, "b": 10})
a.plotly_chart(bars)
moves = (closes[ticker].pct_change().rolling(20).std() * 252**0.5 * 100).dropna()
swing = go.Figure(go.Scatter(x=moves.index, y=moves, line={"width": 1.4, "color": "#d97706"}))
swing.update_layout(title="Volatility over 20 sessions, % a year", height=460, margin={"l": 10, "r": 10, "t": 50, "b": 10})
b.plotly_chart(swing)

agree = results[results["sentiment"] != "Neutral"]
matches = int(((agree["sentiment"] == "Positive") == (agree["car"] > 0)).sum())
c, d, e = st.columns(3)
c.metric("Events with a significant reaction", f"{int(results['significant'].sum())} of {len(results)}")
d.metric("News tone matched the reaction", f"{matches} of {len(agree)}")
biggest = results.loc[results["car"].abs().idxmax()]
e.metric("Biggest reaction", f"{biggest['car']:+.1%}", biggest["event"], delta_color="off", delta_arrow="off")

st.subheader("By kind of event")
types = event_study.by_type(results)
types[["mean_car"]] *= 100
st.dataframe(types, hide_index=True, column_config={
    "event_type": "Kind", "events": "Events", "mean_car": st.column_config.NumberColumn("Average reaction", format="%+.2f%%"),
    "p_value": st.column_config.NumberColumn("p-value", format="%.3f", help="Below 0.05: unlikely to be chance. Needs at least 3 events."),
})

st.subheader("Event by event")
for row in results.sort_values("date", ascending=False).to_dict("records"):
    with st.container(border=True):
        st.markdown(f"**{row['event']}** · {row['session']:%d %b %Y} · {row['event_type']} · {row['impact']} impact · {row['sentiment']} news")
        st.write(event_study.explain(row))
        st.caption(
            f"5 sessions before {row['pre_return']:+.1%} · 5 after {row['post_return']:+.1%} · "
            f"volatility × {row['volatility_ratio']:.1f} · beta {row['beta']:.2f} · p-value {row['p_value']:.3f}"
        )
st.download_button("Download the results (CSV)", results.to_csv(index=False), f"finsight-{ticker}.csv", "text/csv")
