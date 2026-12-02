<div align="center">

# 🏥 System Capacity & Care Load Analytics

### Unaccompanied Children (UAC) Program — HHS / CBP Capacity Dashboard

Turning public HHS daily reporting into a capacity-monitoring and demand-forecasting tool.

[![Live Demo](https://img.shields.io/badge/🚀_Live_Demo-Streamlit-FF4B4B?style=for-the-badge)](https://gpq7gkrzevvgodctr9n7ae.streamlit.app/)
![Python](https://img.shields.io/badge/Python-3.9+-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B?logo=streamlit&logoColor=white)
![Plotly](https://img.shields.io/badge/Plotly-Charts-3F4F75?logo=plotly&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-Data-150458?logo=pandas&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)

**👉 [Open the live dashboard](https://gpq7gkrzevvgodctr9n7ae.streamlit.app/)**

</div>

---

## 📌 Problem Statement

The HHS Unaccompanied Alien Children (UAC) Program publishes daily counts of children in CBP custody and HHS care, but the raw CSV is hard to act on: it has calendar gaps, thousands separators in numbers, and no view of *pressure* on the system.

Shelter managers, healthcare administrators, and policymakers need to answer simple questions:

- How full is the system **right now**?
- Is pressure **building up** or easing?
- What will the load look like in the **next 30 / 60 / 90 days**?

This project answers those questions with a clean, filterable dashboard.

## ✨ Key Features

- **Data cleaning and validation** — removes thousands separators, drops duplicate dates, rebuilds the full daily calendar, interpolates short gaps, and runs logical checks (for example, discharges cannot exceed children in care).
- **15+ engineered capacity metrics** — total system load, net daily intake, backlog, rolling mean/std, volatility index, capacity utilization, discharge offset ratio, intake pressure index, and more.
- **3 forecasting models, backtested** — Linear Regression, Holt Exponential Smoothing, and ARIMA, compared by RMSE, MAE, and MAPE.
- **30 / 60 / 90-day forecasts** with 95% confidence bands and CSV export.
- **Interactive dashboard** — dark theme, sidebar filters (date, year, month), switchable primary metric, KPI cards, and 15+ Plotly charts.
- **Auto-generated insights** — "what happened / why / operational impact / healthcare implication / policy implication" for each key metric.
- **Role-based recommendations** for HHS, healthcare administrators, shelter managers, and policymakers.

## 📸 Screenshots

> Add your screenshots to the `images/` folder and update the paths below.

| Overview | Capacity |
|---|---|
| ![Overview](images/overview.png) | ![Capacity](images/capacity.png) |

| Pressure | Forecast |
|---|---|
| ![Pressure](images/pressure.png) | ![Forecast](images/forecast.png) |

## 📊 Dashboard Tabs

| Tab | What you get |
|---|---|
| 📊 **Overview** | KPI cards, HHS vs CBP trend lines, stacked system load, monthly intake vs discharge, population split, correlation heatmap, data-quality summary |
| 🏗️ **Capacity** | 7-day and 30-day rolling mean ± std bands, moving average vs EMA, capacity utilization gauge, load distribution, outlier view, calendar heatmap |
| ⚠️ **Pressure** | Intake pressure index, volatility index, backlog accumulation, last-14-day net intake, high-pressure windows (≥ 85th percentile), largest single-day swings, net intake by weekday |
| 🔮 **Forecast** | Model comparison table (RMSE / MAE / MAPE), best-model pick, forecast chart with 95% confidence band, CSV download |
| 💡 **Insights** | Auto-written explanations of the current numbers and their operational, healthcare, and policy impact |
| 📋 **Recommendations** | Role-specific guidance for HHS ORR, healthcare administrators, shelter managers, and policymakers |

## 🔍 What the Data Shows

Snapshot from the live dashboard (period **2023-01-12 → 2025-12-21**, 1,075 daily records after cleaning):

| Metric | Value |
|---|---|
| Max system load | 11,762 |
| Highest backlog | 11,481 |
| Avg daily intake | 127.9 |
| Avg daily discharge | 182.7 |
| Discharge offset ratio | 1.74 |
| Avg HHS care load | 6,062.7 |
| Calendar gaps filled | 355 |
| Best backtest model | Holt Exponential Smoothing (lowest RMSE) |

Discharges have outpaced intake on average, so the system's total load has fallen well below its peak of 11,762.

> Numbers change with the date filters you pick in the sidebar and with new data.

## 🔮 Forecasting Methodology

1. Hold out the **last 30 days** of history.
2. Train each model on everything before that window.
3. Score each model on the held-out window with **RMSE, MAE, and MAPE**.
4. Highlight the lowest-RMSE model as the default, and let the user pick any model to project **30 / 60 / 90 days** forward with 95% confidence bands.

**Why not Prophet or SARIMA?** Prophet needs a compiled Stan backend that is not reliably installable in locked-down environments, and SARIMA needs a confirmed weekly or monthly cycle. Adding either later is a drop-in change: write a `_prophet_forecast(train, steps)` or `_sarima_forecast(train, steps)` function that returns `(preds, lower, upper)` and register it in `forecast.MODEL_FUNCS`.

## 🛠️ Tech Stack

| Tool | Purpose |
|---|---|
| **Python** | Core language |
| **Pandas / NumPy** | Cleaning, validation, feature engineering |
| **Statsmodels / Scikit-learn** | Holt, ARIMA, and Linear Regression forecasting |
| **Plotly** | Interactive charts |
| **Streamlit** | Web dashboard and deployment |

## 🗂️ Project Structure

```
hhs-analytics/
├── app.py            # Streamlit dashboard (entry point)
├── utils.py          # Data loading, cleaning, validation, feature engineering
├── eda.py            # Plotly chart builders + auto-insight text
├── forecast.py       # Model training, backtesting, forecasting
├── config.py         # Paths, column names, theme, constants
├── requirements.txt
├── data/
│   └── hhs_data.csv  # Source data (HHS public export)
├── assets/           # Reserved for extra static assets
├── images/           # Screenshots for this README
└── report/           # Reserved for exported reports
```

## 🚀 Run Locally

```bash
# 1. Clone the repo
git clone https://github.com/brahmanandmathpati/System-Capacity-Care-Load-Analytics-for-Unaccompanied-Children-UAC-.git
cd System-Capacity-Care-Load-Analytics-for-Unaccompanied-Children-UAC-

# 2. (Optional) create a virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Start the app
streamlit run app.py
```

Open the URL Streamlit prints (usually `http://localhost:8501`). Use the sidebar to filter by date, year, and month, switch the primary metric, toggle forecasting, and pick a forecast horizon. Cleaned data and forecasts can be downloaded as CSV.

## 🧩 Data Notes

- **Source:** HHS public daily reporting for the Unaccompanied Alien Children Program (apprehensions, CBP custody, transfers, HHS care, discharges).
- Thousands separators (such as `"2,484"`) are stripped, a full daily calendar is rebuilt, and short gaps are linearly interpolated.
- "Anomaly" flags are heuristic sanity checks, not a claim about which records are wrong.

## 🔭 Future Improvements

- [ ] Add Facebook Prophet and SARIMA as forecast options
- [ ] Export the full dashboard as a PDF report
- [ ] Automate a daily refresh of the HHS source data
- [ ] Add unit tests for the feature calculations in `utils.py`
- [ ] Add the screenshot gallery to `images/`

## 👨‍💻 Author

**Brahmanand Mathpati** — Final-year B.Tech CSE (AI Specialization)

[![GitHub](https://img.shields.io/badge/GitHub-brahmanandmathpati-181717?logo=github)](https://github.com/brahmanandmathpati)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-brahmanand--mathpati-0A66C2?logo=linkedin)](https://linkedin.com/in/brahmanand-mathpati)
[![Portfolio](https://img.shields.io/badge/Portfolio-brahmanand.mathpati.dev-000000)](https://brahmanand.mathpati.dev)

## 📄 License

MIT — free to use for learning, portfolio, or further development.

---

<div align="center">

⭐ If you found this useful, consider starring the repo.

**[🚀 View the Live Dashboard](https://gpq7gkrzevvgodctr9n7ae.streamlit.app/)**

</div>
