"""Unit tests for SARIMA and XGBoost forecasting engines."""

from __future__ import annotations

import pandas as pd
import pytest

from app.data.fallback_data import build_fallback_series
from app.data.pipeline import align_monthly_panel
from app.models.sarima import fit_and_forecast_sarima
from app.models.xgb_forecaster import fit_and_forecast_xgb


@pytest.fixture
def sample_panel() -> pd.DataFrame:
    """Create a deterministic 96-month macro panel for model unit tests."""
    raw = build_fallback_series(start_date="2015-01-01", periods=108)
    return align_monthly_panel(raw, start_date="2015-01-01")


@pytest.mark.parametrize("target", ["hicp_yoy", "eur_usd"])
def test_sarima_forecast_shapes_dates_and_ci_bounds(sample_panel: pd.DataFrame, target: str) -> None:
    horizon = 6
    result = fit_and_forecast_sarima(
        sample_panel[target],
        horizon=horizon,
        target_col=target,
        auto_order=True,
    )

    assert len(result.forecasts) == horizon
    assert len(result.order) == 3
    assert len(result.seasonal_order) == 4
    assert result.aic == result.aic  # finite check

    last_hist = sample_panel.index[-1]
    widths: list[float] = []
    for step, fc in enumerate(result.forecasts, start=1):
        expected_date = (last_hist + pd.DateOffset(months=step)).strftime("%Y-%m-%d")
        assert fc.date == expected_date
        assert fc.horizon == step
        assert fc.ci_lower <= fc.point <= fc.ci_upper
        widths.append(fc.ci_upper - fc.ci_lower)

    # Analytical state-space CIs widen over horizon
    assert widths[-1] >= widths[0]


def test_sarima_validates_minimum_observations(sample_panel: pd.DataFrame) -> None:
    with pytest.raises(ValueError):
        fit_and_forecast_sarima(sample_panel["hicp_yoy"].iloc[:12], horizon=3)

    with pytest.raises(ValueError):
        fit_and_forecast_sarima(sample_panel["hicp_yoy"], horizon=0)


@pytest.mark.parametrize("target", ["hicp_yoy", "eur_usd"])
def test_xgb_forecast_bounds_monotonic_margins_and_importances(
    sample_panel: pd.DataFrame,
    target: str,
) -> None:
    horizon = 6
    result = fit_and_forecast_xgb(sample_panel, target_col=target, horizon=horizon)

    assert len(result.forecasts) == horizon
    assert len(result.feature_importances) > 0
    assert result.calibration_samples > 0

    # Feature importances should be sorted descending and normalized
    imps = [fi.importance for fi in result.feature_importances]
    assert imps == sorted(imps, reverse=True)
    assert sum(imps) <= 1.01

    last_hist = sample_panel.index[-1]
    widths: list[float] = []
    for step, fc in enumerate(result.forecasts, start=1):
        expected_date = (last_hist + pd.DateOffset(months=step)).strftime("%Y-%m-%d")
        assert fc.date == expected_date
        assert fc.horizon == step
        assert fc.ci_lower < fc.point < fc.ci_upper
        widths.append(fc.ci_upper - fc.ci_lower)

    # Conformal margins are enforced non-decreasing across horizons
    for idx in range(1, len(widths)):
        assert widths[idx] >= widths[idx - 1] - 1e-4


def test_xgb_forecast_is_deterministic(sample_panel: pd.DataFrame) -> None:
    res_a = fit_and_forecast_xgb(sample_panel, target_col="hicp_yoy", horizon=3)
    res_b = fit_and_forecast_xgb(sample_panel, target_col="hicp_yoy", horizon=3)
    assert res_a.forecasts == res_b.forecasts
