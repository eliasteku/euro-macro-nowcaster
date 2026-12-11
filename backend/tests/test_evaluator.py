"""Unit tests for walk-forward backtest metrics and expanding-window evaluator."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from app.data.fallback_data import build_fallback_series
from app.data.pipeline import align_monthly_panel
from app.models.evaluator import compute_metrics, run_walk_forward_backtest


def test_compute_metrics_exact_calculations() -> None:
    actuals = np.array([2.0, 4.0, 2.0, 4.0])
    preds = np.array([2.5, 3.5, 2.5, 3.5])
    anchors = np.array([1.5, 4.5, 1.5, 4.5])
    ci_lowers = np.array([1.8, 3.0, 1.8, 3.0])
    ci_uppers = np.array([2.8, 3.9, 2.8, 4.2])  # 4.0 missed in index 1 -> 3/4 = 75%

    m = compute_metrics(actuals, preds, ci_lowers, ci_uppers, anchors)
    assert m.rmse == pytest.approx(0.5, abs=1e-4)
    assert m.mae == pytest.approx(0.5, abs=1e-4)
    # Relative errors: 0.5/2.0=25%, 0.5/4.0=12.5% -> mean = 18.75%
    assert m.mape == pytest.approx(18.75, abs=1e-2)
    assert m.directional_accuracy == pytest.approx(100.0)
    assert m.ci95_coverage == pytest.approx(75.0)


def test_run_walk_forward_backtest_produces_leakage_free_trace() -> None:
    raw = build_fallback_series(start_date="2015-01-01", periods=108)
    panel = align_monthly_panel(raw, start_date="2015-01-01")

    res = run_walk_forward_backtest(
        panel,
        target_col="hicp_yoy",
        horizon=2,
        windows=5,
        sarima_auto=False,
    )

    assert res.target == "hicp_yoy"
    assert res.horizon == 2
    assert res.windows_evaluated == 5
    assert len(res.trace) == 5
    assert res.winner_by_rmse in {"sarima", "xgboost"}

    expected_winner = "xgboost" if res.xgb_metrics.rmse < res.sarima_metrics.rmse else "sarima"
    assert res.winner_by_rmse == expected_winner

    for pt in res.trace:
        origin = pd.Timestamp(pt.origin_date)
        target = pd.Timestamp(pt.target_date)
        assert target == origin + pd.DateOffset(months=2)
        assert pt.sarima_ci_lower <= pt.sarima_pred <= pt.sarima_ci_upper
        assert pt.xgb_ci_lower <= pt.xgb_pred <= pt.xgb_ci_upper


def test_run_walk_forward_backtest_rejects_short_history() -> None:
    raw = build_fallback_series(start_date="2022-01-01", periods=36)
    panel = align_monthly_panel(raw, start_date="2022-01-01")
    with pytest.raises(ValueError):
        run_walk_forward_backtest(panel, target_col="hicp_yoy", horizon=1, windows=5)
