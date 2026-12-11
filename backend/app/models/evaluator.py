"""Leakage-free expanding-window walk-forward backtesting evaluator."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from app.models.sarima import fit_and_forecast_sarima
from app.models.xgb_forecaster import fit_and_forecast_xgb


@dataclass(frozen=True)
class ModelMetrics:
    """Out-of-sample forecast accuracy and interval calibration metrics."""

    rmse: float
    mae: float
    mape: float
    directional_accuracy: float
    ci95_coverage: float


@dataclass(frozen=True)
class BacktestPoint:
    """Single walk-forward evaluation observation comparing SARIMA and XGBoost."""

    origin_date: str
    target_date: str
    actual: float
    sarima_pred: float
    sarima_ci_lower: float
    sarima_ci_upper: float
    xgb_pred: float
    xgb_ci_lower: float
    xgb_ci_upper: float


@dataclass
class BacktestResult:
    """Walk-forward comparison report across SARIMA and XGBoost."""

    target: str
    horizon: int
    windows_evaluated: int
    sarima_metrics: ModelMetrics
    xgb_metrics: ModelMetrics
    winner_by_rmse: str
    trace: list[BacktestPoint]


def compute_metrics(
    actuals: np.ndarray,
    preds: np.ndarray,
    ci_lowers: np.ndarray,
    ci_uppers: np.ndarray,
    anchors: np.ndarray,
) -> ModelMetrics:
    """Compute RMSE, MAE, MAPE, directional accuracy, and 95% CI empirical coverage."""
    if len(actuals) == 0:
        raise ValueError("Cannot compute metrics on empty arrays.")

    errors = preds - actuals
    rmse = float(np.sqrt(np.mean(errors ** 2)))
    mae = float(np.mean(np.abs(errors)))

    # Safe MAPE denominator avoids division by zero when inflation crosses 0.0%
    safe_denom = np.maximum(np.abs(actuals), 1e-3)
    mape = float(np.mean(np.abs(errors) / safe_denom) * 100.0)

    actual_dir = np.sign(actuals - anchors)
    pred_dir = np.sign(preds - anchors)
    dir_acc = float(np.mean(actual_dir == pred_dir) * 100.0)

    covered = (actuals >= ci_lowers) & (actuals <= ci_uppers)
    coverage = float(np.mean(covered) * 100.0)

    return ModelMetrics(
        rmse=round(rmse, 4),
        mae=round(mae, 4),
        mape=round(mape, 2),
        directional_accuracy=round(dir_acc, 1),
        ci95_coverage=round(coverage, 1),
    )


def run_walk_forward_backtest(
    panel: pd.DataFrame,
    target_col: str,
    horizon: int = 1,
    windows: int = 12,
    sarima_auto: bool = False,
) -> BacktestResult:
    """Evaluate SARIMA and XGBoost out-of-sample using expanding-window origins."""
    if horizon < 1:
        raise ValueError("horizon must be >= 1.")
    if windows < 2:
        raise ValueError("windows must be >= 2.")

    min_train_len = 40
    max_origin_idx = len(panel) - 1 - horizon
    if max_origin_idx < min_train_len:
        raise ValueError(
            f"Insufficient history ({len(panel)} rows) for walk-forward backtest at horizon={horizon}."
        )

    first_origin_idx = max(min_train_len, max_origin_idx - windows + 1)
    origin_indices = list(range(first_origin_idx, max_origin_idx + 1))

    trace: list[BacktestPoint] = []
    actuals: list[float] = []
    anchors: list[float] = []
    sarima_preds: list[float] = []
    sarima_lows: list[float] = []
    sarima_highs: list[float] = []
    xgb_preds: list[float] = []
    xgb_lows: list[float] = []
    xgb_highs: list[float] = []

    for origin_idx in origin_indices:
        train_slice = panel.iloc[: origin_idx + 1].copy()
        target_idx = origin_idx + horizon
        actual_val = float(panel[target_col].iloc[target_idx])
        anchor_val = float(panel[target_col].iloc[origin_idx])

        sarima_res = fit_and_forecast_sarima(
            train_slice[target_col],
            horizon=horizon,
            target_col=target_col,
            auto_order=sarima_auto,
        )
        xgb_res = fit_and_forecast_xgb(
            train_slice,
            target_col=target_col,
            horizon=horizon,
        )

        s_fc = sarima_res.forecasts[-1]
        x_fc = xgb_res.forecasts[-1]

        actuals.append(actual_val)
        anchors.append(anchor_val)
        sarima_preds.append(s_fc.point)
        sarima_lows.append(s_fc.ci_lower)
        sarima_highs.append(s_fc.ci_upper)
        xgb_preds.append(x_fc.point)
        xgb_lows.append(x_fc.ci_lower)
        xgb_highs.append(x_fc.ci_upper)

        trace.append(
            BacktestPoint(
                origin_date=panel.index[origin_idx].strftime("%Y-%m-%d"),
                target_date=panel.index[target_idx].strftime("%Y-%m-%d"),
                actual=round(actual_val, 4),
                sarima_pred=s_fc.point,
                sarima_ci_lower=s_fc.ci_lower,
                sarima_ci_upper=s_fc.ci_upper,
                xgb_pred=x_fc.point,
                xgb_ci_lower=x_fc.ci_lower,
                xgb_ci_upper=x_fc.ci_upper,
            )
        )

    actuals_arr = np.asarray(actuals, dtype=float)
    anchors_arr = np.asarray(anchors, dtype=float)

    sarima_metrics = compute_metrics(
        actuals=actuals_arr,
        preds=np.asarray(sarima_preds, dtype=float),
        ci_lowers=np.asarray(sarima_lows, dtype=float),
        ci_uppers=np.asarray(sarima_highs, dtype=float),
        anchors=anchors_arr,
    )
    xgb_metrics = compute_metrics(
        actuals=actuals_arr,
        preds=np.asarray(xgb_preds, dtype=float),
        ci_lowers=np.asarray(xgb_lows, dtype=float),
        ci_uppers=np.asarray(xgb_highs, dtype=float),
        anchors=anchors_arr,
    )

    winner = "xgboost" if xgb_metrics.rmse < sarima_metrics.rmse else "sarima"
    return BacktestResult(
        target=target_col,
        horizon=horizon,
        windows_evaluated=len(trace),
        sarima_metrics=sarima_metrics,
        xgb_metrics=xgb_metrics,
        winner_by_rmse=winner,
        trace=trace,
    )
