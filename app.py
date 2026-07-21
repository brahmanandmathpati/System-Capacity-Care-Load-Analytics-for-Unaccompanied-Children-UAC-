"""
app.py
------
System Capacity & Care Load Analytics — Streamlit dashboard entry point.

Run with:  streamlit run app.py
"""

import streamlit as st
import pandas as pd

import config as cfg
import utils
import eda
import forecast

# ---------------------------------------------------------------------------
# Page setup
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title=cfg.APP_TITLE,
    layout="wide",
    initial_sidebar_state="expanded",
    page_icon="🏥",
)

st.markdown(f"""
<style>
.stApp {{ background-color: {cfg.THEME['bg']}; }}
[data-testid="stSidebar"] {{ background-color: {cfg.THEME['panel']}; }}
.kpi-card {{
    background-color: {cfg.THEME['panel']};
    border: 1px solid {cfg.THEME['grid']};
    border-radius: 10px;
    padding: 14px 16px;
    margin-bottom: 8px;
}}
.kpi-label {{ color: {cfg.THEME['muted']}; font-size: 12px; text-transform: uppercase; letter-spacing: .04em; }}
.kpi-value {{ color: {cfg.THEME['text']}; font-size: 24px; font-weight: 700; }}
h1, h2, h3 {{ color: {cfg.THEME['text']}; }}
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Data loading (cached so re-runs from widget interaction are instant)
# ---------------------------------------------------------------------------
@st.cache_data
def get_data():
    return utils.build_dataset()

data_bundle = get_data()
df_full = data_bundle["df"]

# ---------------------------------------------------------------------------
# Sidebar — filters
# ---------------------------------------------------------------------------
st.sidebar.title("🏥 " + cfg.APP_TITLE)
st.sidebar.caption(cfg.APP_SUBTITLE)
st.sidebar.divider()

min_date, max_date = df_full[cfg.COL_DATE].min(), df_full[cfg.COL_DATE].max()
date_range = st.sidebar.date_input(
    "Date range", value=(min_date, max_date), min_value=min_date, max_value=max_date
)
if isinstance(date_range, tuple) and len(date_range) == 2:
    start_date, end_date = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])
else:
    start_date, end_date = min_date, max_date

years = sorted(df_full["year"].unique())
year_filter = st.sidebar.multiselect("Year", years, default=years)

months = list(range(1, 13))
month_filter = st.sidebar.multiselect(
    "Month", months, default=months,
    format_func=lambda m: pd.Timestamp(2020, m, 1).strftime("%b")
)

metric_options = {
    "Total System Load": "total_system_load",
    "HHS Care": cfg.COL_HHS_CARE,
    "CBP Custody": cfg.COL_CBP_CUSTODY,
    "Net Daily Intake": "net_daily_intake",
}
metric_label = st.sidebar.selectbox("Primary metric", list(metric_options.keys()))
metric_col = metric_options[metric_label]

st.sidebar.divider()
enable_forecast = st.sidebar.toggle("Enable forecasting", value=True)
horizon = st.sidebar.select_slider("Forecast horizon (days)", options=cfg.FORECAST_HORIZONS, value=30)

st.sidebar.divider()
csv_bytes = df_full.to_csv(index=False).encode("utf-8")
st.sidebar.download_button("⬇️ Download cleaned data (CSV)", csv_bytes, "hhs_cleaned_data.csv", "text/csv")

# Apply filters
mask = (
    (df_full[cfg.COL_DATE] >= start_date)
    & (df_full[cfg.COL_DATE] <= end_date)
    & (df_full["year"].isin(year_filter))
    & (df_full["month"].isin(month_filter))
)
df = df_full[mask].copy()
if df.empty:
    st.warning("No data in the selected filter range — showing full dataset instead.")
    df = df_full.copy()

# ---------------------------------------------------------------------------
# Header + KPI cards
# ---------------------------------------------------------------------------
st.title(cfg.APP_TITLE)
st.caption(cfg.APP_SUBTITLE + f"  •  {df[cfg.COL_DATE].min().date()} → {df[cfg.COL_DATE].max().date()}")

kpis = utils.kpi_summary(df)

def kpi_card(col, label, value, suffix=""):
    col.markdown(f"""
    <div class="kpi-card">
        <div class="kpi-label">{label}</div>
        <div class="kpi-value">{value}{suffix}</div>
    </div>
    """, unsafe_allow_html=True)

row1 = st.columns(6)
kpi_card(row1[0], "Children Under Care", f"{kpis['total_children_under_care']:,}")
kpi_card(row1[1], "Max System Load", f"{kpis['max_system_load']:,}")
kpi_card(row1[2], "Avg Daily Intake", f"{kpis['avg_daily_intake']:,}")
kpi_card(row1[3], "Avg Daily Discharge", f"{kpis['avg_daily_discharge']:,}")
kpi_card(row1[4], "Net Intake (period)", f"{kpis['net_intake_total']:,}")
kpi_card(row1[5], "Capacity Pressure", f"{kpis['capacity_pressure']}", "%")

row2 = st.columns(6)
kpi_card(row2[0], "Highest Backlog", f"{kpis['highest_backlog']:,}")
kpi_card(row2[1], "Volatility Index", f"{kpis['volatility_index']}")
kpi_card(row2[2], "Discharge Offset Ratio", f"{kpis['discharge_offset_ratio']}")
kpi_card(row2[3], "Avg HHS Load", f"{kpis['avg_hhs_load']:,}")
kpi_card(row2[4], "Avg CBP Load", f"{kpis['avg_cbp_load']:,}")
kpi_card(row2[5], "Data Points", f"{len(df):,}")

st.divider()

# ---------------------------------------------------------------------------
# Tabs
# ---------------------------------------------------------------------------
tab_overview, tab_capacity, tab_pressure, tab_forecast, tab_insights, tab_recs = st.tabs(
    ["📊 Overview", "🏗️ Capacity", "⚠️ Pressure", "🔮 Forecast", "💡 Insights", "📋 Recommendations"]
)

# ---- OVERVIEW -------------------------------------------------------------
with tab_overview:
    c1, c2 = st.columns(2)
    with c1:
        st.plotly_chart(eda.line_chart(df, [cfg.COL_HHS_CARE, cfg.COL_CBP_CUSTODY],
                                        "HHS Care vs CBP Custody Over Time",
                                        names=["HHS Care", "CBP Custody"]), use_container_width=True)
    with c2:
        st.plotly_chart(eda.stacked_area_chart(df, "Total System Load (Stacked)"), use_container_width=True)

    c3, c4 = st.columns(2)
    with c3:
        st.plotly_chart(eda.grouped_bar_monthly(df, "Monthly Intake vs Discharge"), use_container_width=True)
    with c4:
        st.plotly_chart(eda.pie_chart(df, "Current Population Split"), use_container_width=True)

    c5, c6 = st.columns(2)
    with c5:
        st.plotly_chart(eda.monthly_heatmap(df, "total_system_load", "Average Load by Month/Year"), use_container_width=True)
    with c6:
        st.plotly_chart(eda.treemap_chart(df, "Load Distribution — Year > Month"), use_container_width=True)

    st.plotly_chart(eda.correlation_heatmap(
        df, [cfg.COL_APPREHENDED, cfg.COL_CBP_CUSTODY, cfg.COL_TRANSFERRED, cfg.COL_HHS_CARE, cfg.COL_DISCHARGED],
        "Correlation Between Raw Metrics"), use_container_width=True)

    with st.expander("📄 Dataset Overview / Data Quality"):
        st.write(f"**Rows after cleaning:** {len(df_full):,}  |  **Duplicate dates removed:** {data_bundle['duplicates']}  |  "
                 f"**Missing values imputed:** {data_bundle['missing_before']}  |  **Calendar gaps filled:** {data_bundle['date_gaps']}  |  "
                 f"**Anomalies flagged:** {len(data_bundle['anomalies'])}")
        st.dataframe(df_full.describe().T, use_container_width=True)

# ---- CAPACITY --------------------------------------------------------------
with tab_capacity:
    c1, c2 = st.columns(2)
    with c1:
        st.plotly_chart(eda.rolling_stats_chart(df, "total_system_load", 7, "7-Day Rolling Mean ± Std"), use_container_width=True)
    with c2:
        st.plotly_chart(eda.rolling_stats_chart(df, "total_system_load", 30, "30-Day Rolling Mean ± Std"), use_container_width=True)

    c3, c4 = st.columns(2)
    with c3:
        st.plotly_chart(eda.line_chart(df, ["moving_average_30", "ema"], "Moving Average vs EMA", names=["30d MA", "EMA"]), use_container_width=True)
    with c4:
        st.plotly_chart(eda.gauge_chart(kpis["capacity_pressure"], "Capacity Utilization Index"), use_container_width=True)

    c5, c6 = st.columns(2)
    with c5:
        st.plotly_chart(eda.histogram_chart(df, "total_system_load", "Distribution of Total System Load"), use_container_width=True)
    with c6:
        st.plotly_chart(eda.box_plot(df, "total_system_load", "month_name", "System Load by Month (Outlier View)"), use_container_width=True)

    st.plotly_chart(eda.calendar_heatmap(df, "total_system_load", "Calendar Heatmap — Total System Load"), use_container_width=True)

# ---- PRESSURE ---------------------------------------------------------------
with tab_pressure:
    c1, c2 = st.columns(2)
    with c1:
        st.plotly_chart(eda.line_chart(df, ["intake_pressure_index"], "Intake Pressure Index"), use_container_width=True)
    with c2:
        st.plotly_chart(eda.line_chart(df, ["volatility_index"], "Volatility Index (7-day CV)"), use_container_width=True)

    c3, c4 = st.columns(2)
    with c3:
        st.plotly_chart(eda.line_chart(df, ["backlog_indicator"], "Backlog Accumulation"), use_container_width=True)
    with c4:
        st.plotly_chart(eda.waterfall_chart(df, "Net Daily Intake — Last 14 Days"), use_container_width=True)

    st.subheader("High-Pressure Windows")
    threshold, windows = utils.detect_high_pressure_windows(df)
    st.caption(f"Days flagged high-pressure when total load ≥ {threshold:,.0f} (85th percentile).")
    if windows:
        st.dataframe(pd.DataFrame(windows), use_container_width=True)
    else:
        st.info("No sustained high-pressure windows detected in the selected range.")

    st.subheader("Largest Single-Day Changes")
    st.dataframe(utils.largest_daily_changes(df, 10), use_container_width=True)

    st.plotly_chart(eda.violin_plot(df, "net_daily_intake", "day_of_week", "Net Intake Distribution by Day of Week"), use_container_width=True)

# ---- FORECAST ---------------------------------------------------------------
with tab_forecast:
    if not enable_forecast:
        st.info("Forecasting is turned off — enable it from the sidebar toggle.")
    else:
        with st.spinner("Backtesting models..."):
            series_full = df_full.set_index(cfg.COL_DATE)[metric_col].asfreq("D").interpolate()
            comparison = forecast.compare_models(series_full, test_size=30)
            winner = forecast.best_model(comparison)

        st.subheader("Model Comparison (30-day backtest)")
        st.dataframe(comparison.style.highlight_min(subset=["RMSE", "MAE", "MAPE"], color="#1E3A34"),
                     use_container_width=True)
        st.success(f"✅ Best model by RMSE: **{winner}**")

        chosen_model = st.selectbox("Model to project forward", list(forecast.MODEL_FUNCS.keys()),
                                     index=list(forecast.MODEL_FUNCS.keys()).index(winner))

        fc = forecast.forecast_future(df_full, metric_col, chosen_model, horizon)
        st.plotly_chart(eda.forecast_chart(df_full, fc, metric_col, f"{metric_label} — {horizon}-Day Forecast ({chosen_model})"),
                         use_container_width=True)

        st.download_button("⬇️ Download forecast (CSV)", fc.to_csv(index=False).encode("utf-8"),
                            f"forecast_{metric_col}_{horizon}d.csv", "text/csv")

# ---- INSIGHTS ---------------------------------------------------------------
with tab_insights:
    st.markdown(eda.generate_insight("overview", df))
    st.divider()
    st.markdown(eda.generate_insight("capacity", df))
    st.divider()
    st.markdown(eda.generate_insight("pressure", df))
    st.divider()
    st.markdown(eda.generate_insight("volatility", df))
    st.divider()
    st.markdown(eda.generate_insight("backlog", df))

# ---- RECOMMENDATIONS --------------------------------------------------------
with tab_recs:
    st.subheader("Executive Recommendations")
    r1, r2 = st.columns(2)
    with r1:
        st.markdown("""
**For HHS Office of Refugee Resettlement**
- Prioritize sponsor-vetting throughput when the Intake Pressure Index stays above 1 for 7+ consecutive days.
- Use the Backlog Indicator as a standing agenda item in weekly capacity reviews.

**For Healthcare Administrators**
- Pre-position medical and behavioral-health staffing ahead of forecast windows where the Capacity Utilization Index is projected above 85%.
- Track the Discharge Offset Ratio; a sustained value below 1 means discharges aren't keeping pace with new arrivals.
        """)
    with r2:
        st.markdown("""
**For Shelter Managers**
- Use High-Pressure Window alerts to trigger overflow/surge protocols before beds are exhausted.
- Cross-reference the Calendar Heatmap to anticipate recurring weekly or seasonal peaks in local staffing plans.

**For Government Policymakers**
- Rising Volatility Index alongside a growing Backlog Indicator is the clearest early signal that additional emergency
  influx-care capacity should be evaluated.
- Use the 30/60/90-day forecast bands (not single-point forecasts) when budgeting, since actuals can land anywhere in
  the shaded confidence range.
        """)

st.divider()
st.caption("Built with Streamlit + Plotly · Data: HHS Unaccompanied Alien Children Program public reporting.")
