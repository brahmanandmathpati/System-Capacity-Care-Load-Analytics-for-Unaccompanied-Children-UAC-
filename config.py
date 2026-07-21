"""
config.py
---------
Central configuration for the System Capacity & Care Load Analytics project.
Keeping these values in one place makes the rest of the codebase easy to read
and easy to change later (e.g. if the raw column names in the CSV change).
"""

from pathlib import Path

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "data" / "hhs_data.csv"

# ---------------------------------------------------------------------------
# Raw column names (exactly as they appear in the HHS CSV export)
# ---------------------------------------------------------------------------
COL_DATE = "Date"
COL_APPREHENDED = "Children apprehended and placed in CBP custody*"
COL_CBP_CUSTODY = "Children in CBP custody"
COL_TRANSFERRED = "Children transferred out of CBP custody"
COL_HHS_CARE = "Children in HHS Care"
COL_DISCHARGED = "Children discharged from HHS Care"

RAW_NUMERIC_COLS = [
    COL_APPREHENDED,
    COL_CBP_CUSTODY,
    COL_TRANSFERRED,
    COL_HHS_CARE,
    COL_DISCHARGED,
]

# ---------------------------------------------------------------------------
# App appearance
# ---------------------------------------------------------------------------
APP_TITLE = "System Capacity & Care Load Analytics"
APP_SUBTITLE = "Unaccompanied Children Program — HHS / CBP Capacity Dashboard"

# Dark theme palette used across every Plotly chart for visual consistency
THEME = {
    "bg": "#0E1117",
    "panel": "#161A23",
    "grid": "#262B36",
    "text": "#E6E6E6",
    "muted": "#9AA1AC",
    "accent": "#4FD1C5",      # teal   - HHS Care
    "accent2": "#F6AD55",     # orange - CBP Custody
    "accent3": "#FC8181",     # red    - pressure / risk
    "accent4": "#68A0FA",     # blue   - forecast
    "good": "#68D391",
}

PLOTLY_TEMPLATE = "plotly_dark"

# ---------------------------------------------------------------------------
# Analytics parameters
# ---------------------------------------------------------------------------
ROLLING_WINDOWS = [7, 14, 30]
EMA_SPAN = 14
FORECAST_HORIZONS = [30, 60, 90]
HIGH_PRESSURE_PERCENTILE = 0.85   # top 15% of total load = "high pressure" day
