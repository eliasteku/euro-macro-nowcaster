"""Direct multi-horizon XGBoost forecaster with conformalized 95% confidence intervals."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from xgboost import XGBRegressor

from app.data.pipeline import build_latest_feature_row, build_supervised_dataset
from app.models.sarima import ForecastPoint


@dataclass(frozen=True)
class FeatureImportanceItem:
    """Normalized feature importance score."""

    feature: str
    importance: float


@dataclass
class XgbForecastResult:
    """XGBoost multi-horizon forecast output, calibrated 95% CIs, and feature importances."""

    forecasts: list[ForecastPoint]
    feature_importances: list[FeatureImportanceItem]
    calibration_samples: int


def _make_regressor(random_state: int = 42) -> XGBRegressor:
    """Create a regularized XGBoost regressor suitable for macro monthly sample sizes."""
    return XGBRegressor(
        n_estimators=120,
        max_depth=3,
        learning_rate=0.05,
        subsample=0.85,
        colsample_bytree=0.85,
        reg_alpha=0.2,
        reg_lambda=1.5,
        min_child_weight=3,
        objective="reg:squarederror",
        random_state=random_state,
        n_jobs=1,
    )


def _calibrate_conformal_margin(
    X: pd.DataFrame,
    y: pd.Series,
    min_train_rows: int = 24,
    alpha: float = 0.05,
) -> tuple[float, int]:
    """Estimate a finite-sample conformal 95% half-width from expanding time-series residuals."""
    n = len(X)
    if n <= min_train_rows + 4:
        # Fallback when calibration history is very short: scaled target dispersion
        std_val = float(y.std(ddof=1)) if len(y) > 1 else 0.1
        return max(1.96 * std_val, 1e-4), 0

    # Evaluate expanding-window OOF residuals across up to 8 evenly spaced calibration origins
    start_idx = max(min_train_rows, int(n * 0.55))
    eval_indices = np.linspace(start_idx, n - 1, num=min(8, n - start_idx), dtype=int)
    eval_indices = np.unique(eval_indices)

    abs_residuals: list[float] = []
    for idx in eval_indices:
        X_tr, y_tr = X.iloc[:idx], y.iloc[:idx]
        X_va, y_va = X.iloc[[idx]], y.iloc[idx]
        model = _make_regressor(random_state=42)
        model.fit(X_tr, y_tr)
        pred = float(model.predict(X_va)[0])
        abs_residuals.append(abs(float(y_va) - pred))

    # Also blend in-sample residual scale when OOF count is small so intervals stay conservative
    m = len(abs_residuals)
    if m == 0:
        return max(1.96 * float(y.std(ddof=1)), 1e-4), 0

    sorted_res = np.sort(np.asarray(abs_residuals, dtype=float))
    # Finite-sample conformal quantile index: ceil((m + 1) * (1 - alpha)) / m clamped to [0, 1]
    q_level = min(1.0, np.ceil((m + 1) * (1.0 - alpha)) / m)
    conformal_q = float(np.quantile(sorted_res, q_level))

    # Guard against near-zero intervals on ultra-smooth synthetic data
    min_floor = max(0.25 * float(y.std(ddof=1)), 1e-4)
    return max(conformal_q, min_floor), m


def fit_and_forecast_xgb(
    panel: pd.DataFrame,
    target_col: str,
    horizon: int,
    alpha: float = 0.05,
) -> XgbForecastResult:
    """Fit direct multi-horizon XGBoost models and produce forecasts with 95% CIs."""
    if horizon < 1:
        raise ValueError("horizon must be >= 1.")
    if len(panel) < 36:
        raise ValueError("At least 36 monthly observations are required for XGBoost lag features.")

    # Predict change (y_{t+h} - y_t) for non-stationary FX levels so trees extrapolate smoothly
    predict_change = target_col == "eur_usd"
    latest_X = build_latest_feature_row(panel, target_col=target_col)
    latest_level = float(panel[target_col].iloc[-1])
    future_dates = pd.date_range(
        start=panel.index[-1] + pd.DateOffset(months=1),
        periods=horizon,
        freq="MS",
    )

    forecasts: list[ForecastPoint] = []
    importance_accumulator = np.zeros(latest_X.shape[1], dtype=float)
    total_calibration_samples = 0
    prev_margin = 0.0

    for step in range(1, horizon + 1):
        X, y = build_supervised_dataset(
            panel,
            target_col=target_col,
            horizon=step,
            predict_change=predict_change,
        )
        if len(X) < 18:
            raise ValueError(f"Insufficient training rows ({len(X)}) at horizon={step}.")

        # Align columns strictly to latest_X
        X = X[latest_X.columns]
        margin, cal_count = _calibrate_conformal_margin(X, y, min_train_rows=18, alpha=alpha)
        total_calibration_samples += cal_count

        # Enforce non-shrinking uncertainty as forecast horizon increases
        effective_margin = max(margin, prev_margin)
        prev_margin = effective_margin

        model = _make_regressor(random_state=42 + step)
        model.fit(X, y)
        importance_accumulator += model.feature_importances_

        raw_pred = float(model.predict(latest_X)[0])
        point = latest_level + raw_pred if predict_change else raw_pred
        ci_lower = point - effective_margin
        ci_upper = point + effective_margin

        forecasts.append(
            ForecastPoint(
                date=future_dates[step - 1].strftime("%Y-%m-%d"),
                horizon=step,
                point=round(point, 4),
                ci_lower=round(ci_lower, 4),
                ci_upper=round(ci_upper, 4),
            )
        )

    avg_importances = importance_accumulator / float(horizon)
    total_imp = float(avg_importances.sum())
    if total_imp > 0:
        avg_importances = avg_importances / total_imp

    ranked = sorted(
        zip(latest_X.columns, avg_importances),
        key=lambda item: float(item[1]),
        reverse=True,
    )
    top_features = [
        FeatureImportanceItem(feature=str(feat), importance=round(float(score), 4))
        for feat, score in ranked[:10]
    ]

    return XgbForecastResult(
        forecasts=forecasts,
        feature_importances=top_features,
        calibration_samples=total_calibration_samples,
    )
