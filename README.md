# 🏥 System Capacity & Care Load Analytics
### Unaccompanied Children Program — HHS / CBP Capacity Dashboard

![Python](https://img.shields.io/badge/Python-3.10+-blue)
![Streamlit](https://img.shields.io/badge/Streamlit-1.35-red)
![Plotly](https://img.shields.io/badge/Plotly-Interactive-lightgrey)
![License](https://img.shields.io/badge/License-MIT-green)

A Streamlit + Plotly analytics dashboard that turns HHS's public daily
reporting on the Unaccompanied Alien Children Program into a system-capacity
monitoring tool: current load, pressure trends, and a short-term demand
forecast.

---

## 🎯 What this project does

- Cleans and validates the raw HHS daily CSV (missing values, duplicate
  dates, calendar gaps, and basic logical checks like "discharges can't
  exceed the number of children in care").
- Engineers 15+ capacity metrics: total system load, net daily intake,
  backlog, rolling mean/std, volatility, capacity utilization, discharge
  offset ratio, intake pressure index, and more.
- Backtests three forecasting models (Linear Regression, Holt Exponential
  Smoothing, ARIMA) and lets you project **30 / 60 / 90 days** forward with
  confidence bands.
- Presents everything in a dark-themed, filterable, tabbed dashboard with
  KPI cards, 15+ chart types, auto-generated insights, and role-based
  recommendations (HHS, healthcare administrators, shelter managers,
  policymakers).

---

## 🗂️ Project structure

```
hhs-analytics/
├── app.py              # Streamlit dashboard (entry point)
├── utils.py            # Data loading, cleaning, validation, feature engineering
├── eda.py              # Plotly chart builders + auto-insight text
├── forecast.py         # Model training, backtesting, forecasting
├── config.py           # Paths, column names, theme, constants
├── requirements.txt
├── data/
│   └── hhs_data.csv    # Source data (HHS public export)
├── assets/             # (reserved for extra static assets)
├── images/             # (reserved for README screenshots)
└── report/             # (reserved for exported PDF/CSV reports)
```

---

## 🚀 Installation

```bash
git clone <this-repo>
cd hhs-analytics
pip install -r requirements.txt
```

## ▶️ Usage

```bash
streamlit run app.py
```

Then open the local URL Streamlit prints (usually `http://localhost:8501`).
Use the sidebar to filter by date/year/month, switch the primary metric,
toggle forecasting on/off, and pick a forecast horizon. Cleaned data and
forecast results can both be downloaded as CSV from the sidebar / Forecast
tab.

---

## 📊 Dashboard tabs

| Tab | Contents |
|---|---|
| **Overview** | Trend lines, stacked area, monthly bars, population split, correlation heatmap, data-quality summary |
| **Capacity** | Rolling mean/std bands, moving average vs. EMA, utilization gauge, distribution & outlier views, calendar heatmap |
| **Pressure** | Intake pressure index, volatility index, backlog trend, waterfall of recent net intake, high-pressure window detector, largest single-day swings |
| **Forecast** | Model comparison table (RMSE/MAE/MAPE), best-model recommendation, interactive forecast chart with confidence band, CSV export |
| **Insights** | Auto-generated "what happened / why / operational impact / healthcare implication / policy implication" write-ups |
| **Recommendations** | Role-specific executive guidance for HHS, healthcare administrators, shelter managers, and policymakers |

---

## 🔮 Forecasting methodology

Each model is backtested on the **last 30 days** of history (trained on
everything before that window, then scored against it) using RMSE, MAE, and
MAPE. The dashboard highlights the lowest-RMSE model as the default choice,
but you can manually pick any of the three to project forward.

**Note on scope:** the original design brief also called for Facebook
Prophet and SARIMA. Prophet requires a compiled Stan backend that isn't
reliably installable in locked-down/offline environments, and SARIMA's
seasonal order needs a confirmed weekly/monthly cycle to be meaningful for
this series. Linear Regression, Holt's Exponential Smoothing, and ARIMA
cover the same "compare multiple models, pick the best by error" workflow
without silently failing at runtime. Adding Prophet or SARIMA later is a
drop-in change — implement a `_prophet_forecast(train, steps)` /
`_sarima_forecast(train, steps)` function with the same
`(preds, lower, upper)` signature and add it to `forecast.MODEL_FUNCS`.

---

## 🧩 Data notes

- Source: HHS's publicly reported daily counts for the Unaccompanied Alien
  Children Program (apprehensions, CBP custody, transfers, HHS care,
  discharges).
- Thousands separators (`"2,484"`) are stripped during cleaning; a full
  daily calendar is reconstructed and short gaps are linearly interpolated.
- "Anomaly" flags are heuristic sanity checks (e.g. discharges exceeding
  the current HHS-care population) — they are a data-quality aid, not a
  claim about which records are wrong.

---

## 🛠️ Future improvements

- [ ] Add Facebook Prophet and SARIMA as additional forecast options
- [ ] PDF export of the full dashboard (currently CSV export only)
- [ ] Automated daily re-scrape of the HHS source data
- [ ] Unit tests for `utils.py` feature calculations
- [ ] Screenshot gallery in `images/` for this README.

---

## 📄 License

MIT — use freely for learning, portfolio, or further development.
