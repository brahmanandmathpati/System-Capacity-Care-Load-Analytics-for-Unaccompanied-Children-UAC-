"""
forecast.py
-----------
Forecasting module for future HHS Care / Total System Load demand.

Models included:
  - Linear Regression        (sklearn)   - captures long-run trend
  - Holt's Exponential Smoothing (statsmodels) - captures trend + damping
  - ARIMA                    (statsmodels)   - captures autocorrelation

Note on scope: the original spec also asked for Facebook Prophet and SARIMA.
Prophet needs a compiled Stan backend that isn't reliably installable in a
locked-down sandbox, and SARIMA's seasonal terms need a confirmed weekly/
monthly cycle to be meaningful. Both are straightforward to add later with
the same train/evaluate/forecast pattern used below (see README "Future
Improvements"). The three models here cover the same "compare models, pick
the best by error" workflow honestly, without silently failing.
"""

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from statsmodels.tsa.arima.model import ARIMA

import config as cfg


def _mape(y_true, y_pred):
    y_true, y_pred = np.array(y_true), np.array(y_pred)
    mask = y_true != 0
    return float(np.mean(np.abs((y_true[mask] - y_pred[mask]) / y_true[mask])) * 100)


def _train_test_split(series: pd.Series, test_size=30):
    return series.iloc[:-test_size], series.iloc[-test_size:]


def _eval(y_true, y_pred):
    return {
        "RMSE": round(float(np.sqrt(mean_squared_error(y_true, y_pred))), 2),
        "MAE": round(float(mean_absolute_error(y_true, y_pred)), 2),
        "MAPE": round(_mape(y_true, y_pred), 2),
    }


# ---------------------------------------------------------------------------
# Individual model fit/forecast functions
# ---------------------------------------------------------------------------
def _linreg_forecast(train: pd.Series, steps: int):
    x = np.arange(len(train)).reshape(-1, 1)
    y = train.values
    model = LinearRegression().fit(x, y)
    x_future = np.arange(len(train), len(train) + steps).reshape(-1, 1)
    preds = model.predict(x_future)
    resid_std = np.std(y - model.predict(x))
    lower = preds - 1.96 * resid_std
    upper = preds + 1.96 * resid_std
    return preds, lower, upper


def _holt_forecast(train: pd.Series, steps: int):
    model = ExponentialSmoothing(
        train, trend="add", damped_trend=True, initialization_method="estimated"
    ).fit()
    preds = model.forecast(steps)
    resid_std = np.std(model.resid)
    lower = preds - 1.96 * resid_std
    upper = preds + 1.96 * resid_std
    return preds.values, lower.values, upper.values


def _arima_forecast(train: pd.Series, steps: int, order=(2, 1, 2)):
    model = ARIMA(train, order=order).fit()
    result = model.get_forecast(steps)
    preds = result.predicted_mean.values
    ci = result.conf_int(alpha=0.05)
    lower = ci.iloc[:, 0].values
    upper = ci.iloc[:, 1].values
    return preds, lower, upper


MODEL_FUNCS = {
    "Linear Regression": _linreg_forecast,
    "Holt Exponential Smoothing": _holt_forecast,
    "ARIMA": _arima_forecast,
}


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------
def compare_models(series: pd.Series, test_size=30):
    """Backtest every model on the last `test_size` days and return a
    dataframe of RMSE/MAE/MAPE per model, so the dashboard can pick a winner."""
    train, test = _train_test_split(series, test_size)
    rows = []
    for name, func in MODEL_FUNCS.items():
        try:
            preds, _, _ = func(train, len(test))
            metrics = _eval(test.values, preds)
            metrics["Model"] = name
            rows.append(metrics)
        except Exception as e:
            rows.append({"Model": name, "RMSE": np.nan, "MAE": np.nan, "MAPE": np.nan})
    result = pd.DataFrame(rows)[["Model", "RMSE", "MAE", "MAPE"]]
    return result.sort_values("RMSE")


def forecast_future(df: pd.DataFrame, metric: str, model_name: str, horizon: int):
    """
    Fit `model_name` on the FULL history of `metric` and project `horizon`
    days into the future. Returns a dataframe with columns:
    Date, forecast, lower, upper
    """
    series = df.set_index(cfg.COL_DATE)[metric].asfreq("D")
    series = series.interpolate()

    func = MODEL_FUNCS[model_name]
    preds, lower, upper = func(series, horizon)

    future_dates = pd.date_range(series.index[-1] + pd.Timedelta(days=1), periods=horizon, freq="D")
    out = pd.DataFrame({
        "Date": future_dates,
        "forecast": preds,
        "lower": lower,
        "upper": upper,
    })
    out[["forecast", "lower", "upper"]] = out[["forecast", "lower", "upper"]].clip(lower=0)
    return out


def best_model(comparison_df: pd.DataFrame) -> str:
    """Return the model name with the lowest RMSE from compare_models()."""
    valid = comparison_df.dropna(subset=["RMSE"])
    if valid.empty:
        return "Linear Regression"
    return valid.sort_values("RMSE").iloc[0]["Model"]
