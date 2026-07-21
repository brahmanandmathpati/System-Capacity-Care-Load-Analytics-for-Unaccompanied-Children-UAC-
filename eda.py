"""
eda.py
------
Reusable Plotly chart builders + automatic insight text generation.
Kept separate from app.py so the dashboard file stays focused on layout.
"""

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

import config as cfg

T = cfg.THEME


def _layout(fig, title=None, height=380):
    fig.update_layout(
        template=cfg.PLOTLY_TEMPLATE,
        paper_bgcolor=T["bg"],
        plot_bgcolor=T["bg"],
        font=dict(color=T["text"], size=12),
        title=title,
        height=height,
        margin=dict(l=40, r=20, t=50 if title else 20, b=30),
        legend=dict(bgcolor="rgba(0,0,0,0)"),
    )
    fig.update_xaxes(gridcolor=T["grid"])
    fig.update_yaxes(gridcolor=T["grid"])
    return fig


# ---------------------------------------------------------------------------
# Time series charts
# ---------------------------------------------------------------------------
def line_chart(df, y_cols, title, names=None):
    fig = go.Figure()
    colors = [T["accent"], T["accent2"], T["accent3"], T["accent4"]]
    for i, col in enumerate(y_cols):
        fig.add_trace(go.Scatter(
            x=df[cfg.COL_DATE], y=df[col], mode="lines",
            name=(names[i] if names else col),
            line=dict(color=colors[i % len(colors)], width=2),
        ))
    return _layout(fig, title)


def stacked_area_chart(df, title):
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df[cfg.COL_DATE], y=df[cfg.COL_CBP_CUSTODY], name="CBP Custody",
        stackgroup="one", line=dict(width=0.5, color=T["accent2"]),
    ))
    fig.add_trace(go.Scatter(
        x=df[cfg.COL_DATE], y=df[cfg.COL_HHS_CARE], name="HHS Care",
        stackgroup="one", line=dict(width=0.5, color=T["accent"]),
    ))
    return _layout(fig, title)


def rolling_stats_chart(df, base_col, window, title):
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=df[cfg.COL_DATE], y=df[base_col], name="Actual",
                              line=dict(color=T["muted"], width=1)))
    fig.add_trace(go.Scatter(x=df[cfg.COL_DATE], y=df[f"rolling_mean_{window}"],
                              name=f"{window}-day Mean", line=dict(color=T["accent"], width=2)))
    upper = df[f"rolling_mean_{window}"] + df[f"rolling_std_{window}"]
    lower = df[f"rolling_mean_{window}"] - df[f"rolling_std_{window}"]
    fig.add_trace(go.Scatter(x=df[cfg.COL_DATE], y=upper, line=dict(width=0), showlegend=False))
    fig.add_trace(go.Scatter(x=df[cfg.COL_DATE], y=lower, line=dict(width=0),
                              fill="tonexty", fillcolor="rgba(79,209,197,0.15)",
                              name=f"±1 Std ({window}d)"))
    return _layout(fig, title)


def bar_chart(df, x_col, y_col, title, color=None):
    fig = px.bar(df, x=x_col, y=y_col, color_discrete_sequence=[color or T["accent"]])
    return _layout(fig, title)


def grouped_bar_monthly(df, title):
    monthly = df.groupby(["year", "month"]).agg(
        intake=(cfg.COL_TRANSFERRED, "sum"),
        discharge=(cfg.COL_DISCHARGED, "sum"),
    ).reset_index()
    monthly["label"] = monthly["year"].astype(str) + "-" + monthly["month"].astype(str).str.zfill(2)
    fig = go.Figure()
    fig.add_trace(go.Bar(x=monthly["label"], y=monthly["intake"], name="Intake (Transfers)", marker_color=T["accent2"]))
    fig.add_trace(go.Bar(x=monthly["label"], y=monthly["discharge"], name="Discharges", marker_color=T["accent"]))
    fig.update_layout(barmode="group")
    return _layout(fig, title)


def monthly_heatmap(df, value_col, title):
    pivot = df.pivot_table(index="month_name", columns="year", values=value_col, aggfunc="mean")
    month_order = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    pivot = pivot.reindex([m for m in month_order if m in pivot.index])
    fig = px.imshow(pivot, aspect="auto", color_continuous_scale="Teal")
    return _layout(fig, title, height=420)


def calendar_heatmap(df, value_col, title):
    tmp = df.copy()
    tmp["dow"] = tmp[cfg.COL_DATE].dt.dayofweek
    tmp["week_of_year"] = tmp[cfg.COL_DATE].dt.isocalendar().week.astype(int)
    tmp["year"] = tmp[cfg.COL_DATE].dt.year
    latest_year = tmp["year"].max()
    tmp = tmp[tmp["year"] == latest_year]
    pivot = tmp.pivot_table(index="dow", columns="week_of_year", values=value_col, aggfunc="mean")
    fig = px.imshow(pivot, aspect="auto", color_continuous_scale="Turbo",
                     labels=dict(x="Week of Year", y="Day of Week (0=Mon)", color=value_col))
    return _layout(fig, f"{title} ({latest_year})", height=300)


def correlation_heatmap(df, cols, title):
    corr = df[cols].corr()
    fig = px.imshow(corr, text_auto=".2f", aspect="auto", color_continuous_scale="RdBu_r", zmin=-1, zmax=1)
    return _layout(fig, title, height=450)


def pie_chart(df, title):
    values = [df[cfg.COL_CBP_CUSTODY].iloc[-1], df[cfg.COL_HHS_CARE].iloc[-1]]
    fig = px.pie(names=["CBP Custody", "HHS Care"], values=values,
                 color_discrete_sequence=[T["accent2"], T["accent"]], hole=0.45)
    return _layout(fig, title, height=340)


def treemap_chart(df, title):
    monthly = df.groupby(["year", "month_name"]).agg(load=("total_system_load", "mean")).reset_index()
    monthly["year"] = monthly["year"].astype(str)
    fig = px.treemap(monthly, path=["year", "month_name"], values="load",
                      color="load", color_continuous_scale="Teal")
    return _layout(fig, title, height=420)


def waterfall_chart(df, title, n=14):
    tail = df.tail(n)
    fig = go.Figure(go.Waterfall(
        x=tail[cfg.COL_DATE].dt.strftime("%b %d"),
        y=tail["net_daily_intake"],
        connector=dict(line=dict(color=T["muted"])),
        increasing=dict(marker=dict(color=T["accent3"])),
        decreasing=dict(marker=dict(color=T["good"])),
    ))
    return _layout(fig, title)


def histogram_chart(df, col, title):
    fig = px.histogram(df, x=col, nbins=40, color_discrete_sequence=[T["accent"]])
    return _layout(fig, title, height=320)


def box_plot(df, col, group_col, title):
    fig = px.box(df, x=group_col, y=col, color_discrete_sequence=[T["accent2"]])
    return _layout(fig, title, height=360)


def violin_plot(df, col, group_col, title):
    fig = px.violin(df, x=group_col, y=col, box=True, color_discrete_sequence=[T["accent4"]])
    return _layout(fig, title, height=360)


def gauge_chart(value, title, max_value=100, threshold=85):
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=value,
        title={"text": title, "font": {"size": 14}},
        gauge={
            "axis": {"range": [0, max_value]},
            "bar": {"color": T["accent"]},
            "steps": [
                {"range": [0, max_value * 0.6], "color": "#1E2530"},
                {"range": [max_value * 0.6, max_value * threshold / 100], "color": "#2C2416"},
                {"range": [max_value * threshold / 100, max_value], "color": "#2C1616"},
            ],
            "threshold": {"line": {"color": T["accent3"], "width": 3}, "value": threshold},
        },
    ))
    return _layout(fig, height=260)


def forecast_chart(history_df, forecast_df, metric, title):
    fig = go.Figure()
    hist_tail = history_df.tail(120)
    fig.add_trace(go.Scatter(x=hist_tail[cfg.COL_DATE], y=hist_tail[metric], name="Actual",
                              line=dict(color=T["muted"], width=2)))
    fig.add_trace(go.Scatter(x=forecast_df["Date"], y=forecast_df["upper"], line=dict(width=0), showlegend=False))
    fig.add_trace(go.Scatter(x=forecast_df["Date"], y=forecast_df["lower"], line=dict(width=0),
                              fill="tonexty", fillcolor="rgba(104,160,250,0.2)", name="95% Confidence"))
    fig.add_trace(go.Scatter(x=forecast_df["Date"], y=forecast_df["forecast"], name="Forecast",
                              line=dict(color=T["accent4"], width=2, dash="dash")))
    return _layout(fig, title, height=420)


# ---------------------------------------------------------------------------
# Automatic insight generation
# ---------------------------------------------------------------------------
def generate_insight(kind: str, df: pd.DataFrame) -> str:
    """Return a short, plain-English insight paragraph for a given chart/kind."""
    last = df.iloc[-1]
    week_change = df["total_system_load"].iloc[-1] - df["total_system_load"].iloc[-8] if len(df) > 8 else 0
    direction = "risen" if week_change > 0 else "fallen"

    templates = {
        "overview": (
            f"**What happened:** Total system load is currently {int(last['total_system_load']):,}, "
            f"having {direction} by {abs(int(week_change)):,} over the last 7 days. "
            f"**Why:** this reflects the balance between new transfers into HHS care and discharges out of it. "
            f"**Operational impact:** sustained rises push shelters toward their bed-capacity ceiling. "
            f"**Healthcare implication:** more children in care for longer raises staffing and medical-screening load. "
            f"**Policy implication:** persistent upward pressure typically prompts review of placement and sponsor-vetting throughput."
        ),
        "capacity": (
            f"**What happened:** Capacity utilization is at {last['capacity_utilization_index']:.1f}% of its trailing 90-day peak. "
            f"**Why:** utilization tracks HHS Care population against its own recent maximum, so it rises when care load approaches recent highs. "
            f"**Operational impact:** utilization above ~85% typically means shelters are operating with little slack. "
            f"**Healthcare implication:** high utilization can strain medical/behavioral-health staffing ratios. "
            f"**Policy implication:** it signals when additional emergency influx-care capacity may need to be activated."
        ),
        "pressure": (
            f"**What happened:** The intake pressure index is {last['intake_pressure_index']:.2f} "
            f"(ratio of new arrivals to discharges). "
            f"**Why:** values above 1 mean more children are arriving than leaving care on average. "
            f"**Operational impact:** sustained pressure above 1 grows the backlog shown in the Backlog Indicator. "
            f"**Healthcare implication:** longer average length-of-stay increases cumulative care burden. "
            f"**Policy implication:** persistent pressure argues for faster sponsor reunification processing."
        ),
        "volatility": (
            f"**What happened:** The 7-day volatility index is {last['volatility_index']:.3f}. "
            f"**Why:** it is the ratio of short-term standard deviation to the short-term mean of total load — "
            f"a rough coefficient of variation. **Operational impact:** higher volatility makes staffing and bed-planning "
            f"harder because daily counts swing more relative to their average. **Healthcare implication:** volatile "
            f"populations complicate continuity of medical/behavioral care. **Policy implication:** volatility spikes often "
            f"coincide with border-crossing surges and may warrant contingency staffing plans."
        ),
        "backlog": (
            f"**What happened:** The cumulative backlog indicator has reached {int(last['backlog_indicator']):,}. "
            f"**Why:** it accumulates every day that transfers into care exceeded discharges. "
            f"**Operational impact:** a rising backlog signals the system is falling behind on processing children out of care. "
            f"**Healthcare implication:** longer stays mean more cumulative medical and educational service demand. "
            f"**Policy implication:** a persistently rising backlog is a leading indicator for capacity-expansion decisions."
        ),
    }
    return templates.get(kind, "")
