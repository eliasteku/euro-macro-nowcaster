"""SARIMA forecasting engine using statsmodels state-space SARIMAX."""

from __future__ import annotations

import warnings
from dataclasses import dataclass

import numpy as np
import pandas as pd
from statsmodels.tsa.statespace.sarimax import SARIMAX


@dataclass(frozen=True)
class ForecastPoint:
    """Single horizon forecast point with 95% confidence bounds."""

    date: str
    horizon: int
    point: float
    ci_lower: float
    ci_upper: float


@dataclass
class SarimaResult:
    """SARIMA multi-step forecast output and fitted diagnostics."""

    forecasts: list[ForecastPoint]
    order: tuple[int, int, int]
    seasonal_order: tuple[int, int, int, int]
    aic: float


def _candidate_orders(target_col: str, auto_order: bool) -> list[tuple[tuple[int, int, int], tuple[int, int, int, int]]]:
    """Return candidate (p,d,q)(P,D,Q,12) specifications ordered by parsimony."""
    if target_col == "eur_usd":
        default_spec = ((1, 1, 0), (0, 0, 0, 12))
        candidates = [
            ((1, 1, 0), (0, 0, 0, 12)),
            ((0, 1, 1), (0, 0, 0, 12)),
            ((1, 1, 1), (0, 0, 0, 12)),
            ((1, 1, 1), (1, 0, 1, 12)),
        ]
    else:
        default_spec = ((1, 1, 1), (1, 0, 1, 12))
        candidates = [
            ((1, 1, 1), (1, 0, 1, 12)),
            ((1, 1, 0), (1, 0, 1, 12)),
            ((2, 1, 0), (1, 0, 0, 12)),
            ((1, 0, 1), (1, 0, 1, 12)),
        ]
    return candidates if auto_order else [default_spec]


def _fit_sarimax_spec(
    series: pd.Series,
    order: tuple[int, int, int],
    seasonal_order: tuple[int, int, int, int],
):
    """Fit a single SARIMAX specification with convergence warnings suppressed."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        model = SARIMAX(
            series.astype(float),
            order=order,
            seasonal_order=seasonal_order,
            enforce_stationarity=False,
            enforce_invertibility=False,
        )
        return model.fit(disp=False, maxiter=150)


def fit_and_forecast_sarima(
    series: pd.Series,
    horizon: int,
    target_col: str = "hicp_yoy",
    auto_order: bool = True,
    alpha: float = 0.05,
) -> SarimaResult:
    """Fit SARIMA on a monthly target series and return h-step forecasts with 95% CIs."""
    if horizon < 1:
        raise ValueError("horizon must be >= 1.")

    clean = series.dropna().astype(float).copy()
    if len(clean) < 24:
        raise ValueError("At least 24 monthly observations are required to fit SARIMA.")

    if clean.index.freq is None:
        clean = clean.asfreq("MS")

    best_fit = None
    best_aic = float("inf")
    best_spec: tuple[tuple[int, int, int], tuple[int, int, int, int]] | None = None

    for order, seasonal_order in _candidate_orders(target_col, auto_order=auto_order):
        # Skip seasonal 12-lag terms if history is short
        effective_seasonal = seasonal_order if len(clean) >= 36 else (0, 0, 0, 0)
        try:
            fitted = _fit_sarimax_spec(clean, order=order, seasonal_order=effective_seasonal)
            aic = float(fitted.aic)
            if np.isfinite(aic) and aic < best_aic:
                best_aic = aic
                best_fit = fitted
                best_spec = (order, effective_seasonal)
        except Exception:
            continue

    if best_fit is None or best_spec is None:
        fallback_order = (0, 1, 1)
        fallback_seasonal = (0, 0, 0, 0)
        best_fit = _fit_sarimax_spec(clean, order=fallback_order, seasonal_order=fallback_seasonal)
        best_aic = float(best_fit.aic)
        best_spec = (fallback_order, fallback_seasonal)

    forecast_obj = best_fit.get_forecast(steps=horizon)
    mean_vals = forecast_obj.predicted_mean
    conf = forecast_obj.conf_int(alpha=alpha)

    future_dates = pd.date_range(
        start=clean.index[-1] + pd.DateOffset(months=1),
        periods=horizon,
        freq="MS",
    )

    forecasts: list[ForecastPoint] = []
    for step_idx in range(horizon):
        point = float(mean_vals.iloc[step_idx])
        low = float(conf.iloc[step_idx, 0])
        high = float(conf.iloc[step_idx, 1])
        ci_lower = min(low, point)
        ci_upper = max(high, point)
        forecasts.append(
            ForecastPoint(
                date=future_dates[step_idx].strftime("%Y-%m-%d"),
                horizon=step_idx + 1,
                point=round(point, 4),
                ci_lower=round(ci_lower, 4),
                ci_upper=round(ci_upper, 4),
            )
        )

    return SarimaResult(
        forecasts=forecasts,
        order=best_spec[0],
        seasonal_order=best_spec[1],
        aic=round(best_aic, 2),
    )
