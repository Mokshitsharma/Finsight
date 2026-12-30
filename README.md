<!-- readme-refresh 2026-11 -->
<div align="center">

# 📰 Finsight

**Measures how real-world events moved a stock**

<img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python" /> <img src="https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white" alt="Streamlit" /> <img src="https://img.shields.io/badge/Plotly-3F4F75?style=for-the-badge&logo=plotly&logoColor=white" alt="Plotly" /> <img src="https://img.shields.io/badge/yfinance-720E9E?style=for-the-badge&logo=yahoo&logoColor=white" alt="yfinance" />

</div>

<!-- headline -->
- Separates a stock's **own** reaction from the market's move, for 17 dated events and 10 NSE large caps
- Checked against chance: **22%** of event-day reactions are significant, against **6%** on 200 random days
- Works offline from saved prices when Yahoo Finance does not answer

[**Live demo**](https://finsight-ai-invest-smart.streamlit.app/) · [**Research notes**](docs/RESEARCH_NOTES.md)
<!-- /headline -->

## 📌 Problem Statement

When a stock falls 8% on election day, was that the stock or the whole market? Retail investors see only the headline
move, so they cannot tell a real reaction from a market-wide swing or from normal noise.

## 💡 Solution

Finsight runs an **event study**, the standard method in finance research, and explains the result in one sentence:

1. Learn the stock's normal behaviour from the 120 sessions before the event (`return = alpha + beta × NIFTY return`).
2. Subtract what the market explains. What is left is the abnormal return.
3. Test whether that is larger than the stock's normal ups and downs.

## ✨ Highlights

- Reaction over the event day, two days, day before to day after, or six days, each with a p-value
- Returns for the 5 sessions before and after, change in volatility, and beta
- News tone (VADER) for each event, and how often it matched the reaction
- Average reaction for each kind of event: budgets, rate decisions, geopolitics and politics
- Upload your own events as a CSV, and download the results
- PE, EPS and ROE with a rule-of-thumb Buy, Hold or Caution label

## 📊 Is the method right?

`python -m scripts.check_method` runs the same test on 200 random days without a known event, for all 10 stocks. A fair
test should raise about 5% false alarms.

| Window | Random days significant | Event days significant |
|---|---|---|
| Event day | 6.3% | **21.8%** |
| Event day and the next | 6.0% | **21.8%** |
| Day before to day after | 5.9% | **17.1%** |
| Event day and 5 more | 5.5% | **14.7%** |

## ⚙️ Architecture

```
src/data.py          Yahoo Finance prices (saved copy as fallback) + events, dated by the first session that could react
src/event_study.py   market model -> abnormal return -> p-value, volatility, news tone
src/fundamentals.py  PE, EPS, ROE and label
app.py               Streamlit dashboard
```

**Tech stack:** Python, pandas, NumPy, SciPy, Plotly, Streamlit, yfinance, VADER, pytest.

## 🚀 Run

```bash
git clone https://github.com/Mokshitsharma/Finsight.git
cd Finsight
pip install -r requirements.txt
streamlit run app.py
```

Tests: `pip install -r requirements-dev.txt && pytest` (15 tests, offline). Refresh the saved prices with
`python -m scripts.update_prices`.

## ⚠️ Disclaimer

For education and analysis only. This is not investment advice.

---

<div align="center"><sub>Built by <a href="https://github.com/Mokshitsharma">Mokshit Sharma</a> · <a href="https://mokshitsharma27.vercel.app/">Portfolio</a> · <a href="https://www.linkedin.com/in/mokshit-sharma-75b5ab305">LinkedIn</a></sub></div>
