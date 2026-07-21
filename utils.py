"""
utils.py
--------
Data loading, cleaning, validation and feature engineering for the
System Capacity & Care Load Analytics project.

Everything here is pure pandas/numpy logic with no Streamlit or Plotly
imports, so it can be unit-tested or reused from a notebook independently
of the dashboard.
"""

import numpy as np
import pandas as pd

import config as cfg


# ---------------------------------------------------------------------------
# 1. LOADING + CLEANING
# ---------------------------------------------------------------------------
def load_raw_data(path=cfg.DATA_PATH) -> pd.DataFrame:
    """Read the raw HHS CSV export exactly as downloaded."""
    df = pd.read_csv(path)
    return df


def clean_data(df: pd.DataFrame) -> dict:
    """
    Clean the raw dataframe and return a dict with:
      - 'df'         : cleaned, gap-filled, feature-complete dataframe
      - 'anomalies'  : dataframe of rows that broke a logical constraint
      - 'duplicates' : number of duplicate dates found
      - 'missing_before' : missing value count in the raw numeric columns
      - 'date_gaps' : number of calendar days that had no record at all
    """
    df = df.copy()

    # Drop fully-empty trailing rows (common in HHS CSV exports where the
    # file has blank rows appended after the data table).
    df = df.dropna(how="all")

    # Strip thousands separators ("2,484" -> 2484) and coerce to numeric.
    for col in cfg.RAW_NUMERIC_COLS:
        df[col] = (
            df[col]
            .astype(str)
            .str.replace(",", "", regex=False)
            .str.strip()
        )
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # Parse dates
    df[cfg.COL_DATE] = pd.to_datetime(df[cfg.COL_DATE], errors="coerce")
    df = df.dropna(subset=[cfg.COL_DATE])

    missing_before = int(df[cfg.RAW_NUMERIC_COLS].isna().sum().sum())

    # Detect duplicate dates (keep the last reported value, which is how
    # HHS typically issues corrections for a given day)
    duplicates = int(df.duplicated(subset=[cfg.COL_DATE]).sum())
    df = df.sort_values(cfg.COL_DATE).drop_duplicates(
        subset=[cfg.COL_DATE], keep="last"
    )

    # Build a complete daily calendar so gaps are visible and rolling
    # windows are calculated on evenly spaced time steps.
    full_range = pd.date_range(df[cfg.COL_DATE].min(), df[cfg.COL_DATE].max(), freq="D")
    date_gaps = int(len(full_range) - len(df))

    df = df.set_index(cfg.COL_DATE).reindex(full_range)
    df.index.name = cfg.COL_DATE

    # Fill small gaps with linear interpolation (defensible for slow-moving
    # custody counts), then forward/back-fill any remaining edge gaps.
    df[cfg.RAW_NUMERIC_COLS] = (
        df[cfg.RAW_NUMERIC_COLS].interpolate(method="linear").ffill().bfill()
    )

    # --------------------------------------------------------------
    # Logical validation
    # --------------------------------------------------------------
    anomaly_mask = (
        (df[cfg.COL_TRANSFERRED] > df[cfg.COL_CBP_CUSTODY] * 3)  # implausible spike vs custody
        | (df[cfg.COL_DISCHARGED] > df[cfg.COL_HHS_CARE])
        | (df[cfg.RAW_NUMERIC_COLS] < 0).any(axis=1)
    )
    df["is_anomaly"] = anomaly_mask
    anomalies = df[df["is_anomaly"]].copy()

    df = df.reset_index()

    result = {
        "df": df,
        "anomalies": anomalies.reset_index(),
        "duplicates": duplicates,
        "missing_before": missing_before,
        "date_gaps": date_gaps,
    }
    return result


# ---------------------------------------------------------------------------
# 2. FEATURE ENGINEERING
# ---------------------------------------------------------------------------
def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    """Add every derived metric used across the dashboard."""
    df = df.sort_values(cfg.COL_DATE).reset_index(drop=True)

    cbp = df[cfg.COL_CBP_CUSTODY]
    hhs = df[cfg.COL_HHS_CARE]
    transferred = df[cfg.COL_TRANSFERRED]
    discharged = df[cfg.COL_DISCHARGED]
    apprehended = df[cfg.COL_APPREHENDED]

    # 1. Total system load
    df["total_system_load"] = cbp + hhs

    # 2. Net daily intake (into HHS care)
    df["net_daily_intake"] = transferred - discharged

    # 3. Care load growth rate (daily %, HHS care)
    df["care_load_growth_pct"] = hhs.pct_change().replace([np.inf, -np.inf], np.nan) * 100

    # 4. Backlog indicator: cumulative sum of positive net intake days
    positive_intake = df["net_daily_intake"].clip(lower=0)
    df["backlog_indicator"] = positive_intake.cumsum()

    # 5 & 6. Rolling mean / std of total system load
    for w in cfg.ROLLING_WINDOWS:
        df[f"rolling_mean_{w}"] = df["total_system_load"].rolling(w, min_periods=1).mean()
        df[f"rolling_std_{w}"] = df["total_system_load"].rolling(w, min_periods=1).std().fillna(0)

    # 7. Volatility index = 7-day rolling std / 7-day rolling mean (coefficient of variation)
    df["volatility_index"] = (
        df["rolling_std_7"] / df["rolling_mean_7"].replace(0, np.nan)
    ).fillna(0)

    # 8/10/9. Daily / weekly / monthly change in total system load
    df["daily_change"] = df["total_system_load"].diff()
    df["weekly_change"] = df["total_system_load"].diff(7)
    df["monthly_change"] = df["total_system_load"].diff(30)

    # 11. Moving average (30-day, used as the "trend" line)
    df["moving_average_30"] = df["total_system_load"].rolling(30, min_periods=1).mean()

    # 12. Exponential moving average
    df["ema"] = df["total_system_load"].ewm(span=cfg.EMA_SPAN, adjust=False).mean()

    # 13. Capacity Utilization Index: HHS Care load relative to its own 90-day max
    #     (proxy for "how full" the system is running without a hard-coded bed count)
    rolling_capacity_ref = hhs.rolling(90, min_periods=1).max()
    df["capacity_utilization_index"] = (hhs / rolling_capacity_ref.replace(0, np.nan) * 100).fillna(0)

    # 14. Discharge offset ratio: how much of daily intake is being discharged
    df["discharge_offset_ratio"] = (
        discharged / transferred.replace(0, np.nan)
    ).fillna(0).clip(upper=5)

    # 15. Intake pressure index: apprehensions + transfers relative to discharges
    df["intake_pressure_index"] = (
        (apprehended + transferred) / discharged.replace(0, np.nan)
    ).fillna(0).clip(upper=10)

    # Calendar helpers used throughout EDA / dashboard filters
    df["year"] = df[cfg.COL_DATE].dt.year
    df["month"] = df[cfg.COL_DATE].dt.month
    df["month_name"] = df[cfg.COL_DATE].dt.strftime("%b")
    df["week"] = df[cfg.COL_DATE].dt.isocalendar().week
    df["day_of_week"] = df[cfg.COL_DATE].dt.day_name()

    return df


def build_dataset(path=cfg.DATA_PATH) -> dict:
    """Full pipeline: load -> clean -> engineer. Returns the same dict as
    clean_data(), with 'df' replaced by the fully feature-engineered frame."""
    raw = load_raw_data(path)
    cleaned = clean_data(raw)
    cleaned["df"] = engineer_features(cleaned["df"])
    return cleaned


# ---------------------------------------------------------------------------
# 3. ADVANCED ANALYTICS HELPERS (used by app.py "Pressure" tab)
# ---------------------------------------------------------------------------
def detect_high_pressure_windows(df: pd.DataFrame, percentile=cfg.HIGH_PRESSURE_PERCENTILE):
    """Return contiguous date ranges where total_system_load was in the
    top (1-percentile) of its distribution — i.e. sustained high-pressure periods."""
    threshold = df["total_system_load"].quantile(percentile)
    flag = df["total_system_load"] >= threshold
    groups = (flag != flag.shift()).cumsum()
    windows = []
    for _, g in df[flag].groupby(groups[flag]):
        windows.append({
            "start": g[cfg.COL_DATE].min(),
            "end": g[cfg.COL_DATE].max(),
            "days": len(g),
            "peak_load": g["total_system_load"].max(),
        })
    windows = sorted(windows, key=lambda w: w["days"], reverse=True)
    return threshold, windows


def largest_daily_changes(df: pd.DataFrame, n=10):
    tmp = df[[cfg.COL_DATE, "daily_change"]].dropna()
    return tmp.reindex(tmp["daily_change"].abs().sort_values(ascending=False).index).head(n)


def kpi_summary(df: pd.DataFrame) -> dict:
    """All headline KPI numbers used in the dashboard's KPI cards."""
    return {
        "total_children_under_care": int(df[cfg.COL_HHS_CARE].iloc[-1]),
        "max_system_load": int(df["total_system_load"].max()),
        "avg_daily_intake": round(df[cfg.COL_TRANSFERRED].mean(), 1),
        "avg_daily_discharge": round(df[cfg.COL_DISCHARGED].mean(), 1),
        "net_intake_total": int(df["net_daily_intake"].sum()),
        "capacity_pressure": round(df["capacity_utilization_index"].iloc[-1], 1),
        "highest_backlog": int(df["backlog_indicator"].max()),
        "volatility_index": round(df["volatility_index"].iloc[-1], 3),
        "discharge_offset_ratio": round(df["discharge_offset_ratio"].mean(), 2),
        "avg_hhs_load": round(df[cfg.COL_HHS_CARE].mean(), 1),
        "avg_cbp_load": round(df[cfg.COL_CBP_CUSTODY].mean(), 1),
    }
