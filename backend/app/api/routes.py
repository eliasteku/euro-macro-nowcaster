"""FastAPI endpoints for macro data, SARIMA vs XGBoost forecasts, and backtesting."""

from __future__ import annotations

import math

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, Query

from app.data.pipeline import MacroDataService, MacroDataset
from app.models.evaluator import run_walk_forward_backtest
from app.models.sarima import fit_and_forecast_sarima
from app.models.xgb_forecaster import fit_and_forecast_xgb
from app.schemas import (
    BacktestPointSchema,
    BacktestResponse,
    FeatureImportanceSchema,
    ForecastPointSchema,
    ForecastResponse,
    HealthResponse,
    HistoryPointSchema,
    LatestSnapshot,
    MacroRecord,
    ModelMetricsSchema,
    SarimaPayload,
    SeriesResponse,
    TargetVariable,
    XgbPayload,
)

router = APIRouter(prefix="/api", tags=["nowcaster"])

_shared_service = MacroDataService()


def get_data_service() -> MacroDataService:
    """Dependency provider for MacroDataService (overridable in tests)."""
    return _shared_service


def _clean_opt_float(val: object) -> float | None:
    """Convert numeric cell to rounded float or None if NaN."""
    if val is None or pd.isna(val):
        return None
    f = float(val)
    return None if not math.isfinite(f) else round(f, 4)


def _health_from_dataset(dataset: MacroDataset) -> HealthResponse:
    panel = dataset.panel
    return HealthResponse(
        status="ok",
        data_mode=dataset.data_mode,
        observations=len(panel),
        start_date=panel.index.min().strftime("%Y-%m-%d"),
        latest_date=panel.index.max().strftime("%Y-%m-%d"),
        series_sources=dataset.series_sources,
        fetched_at=dataset.fetched_at,
    )


@router.get("/health", response_model=HealthResponse)
def health_check(service: MacroDataService = Depends(get_data_service)) -> HealthResponse:
    """Return service status, active data provenance, and observation window."""
    dataset = service.get_dataset()
    return _health_from_dataset(dataset)


@router.post("/refresh", response_model=HealthResponse)
def refresh_data(service: MacroDataService = Depends(get_data_service)) -> HealthResponse:
    """Bypass cache and refresh historical macro data from ECB and FRED endpoints."""
    dataset = service.get_dataset(force_refresh=True)
    return _health_from_dataset(dataset)


@router.get("/series", response_model=SeriesResponse)
def get_series(
    months: int = Query(default=120, ge=12, le=360),
    service: MacroDataService = Depends(get_data_service),
) -> SeriesResponse:
    """Return historical aligned monthly macro observations and latest KPI snapshot."""
    dataset = service.get_dataset()
    panel = dataset.panel.tail(months)

    records = [
        MacroRecord(
            date=idx.strftime("%Y-%m-%d"),
            hicp_index=round(float(row["hicp_index"]), 4),
            hicp_yoy=round(float(row["hicp_yoy"]), 4),
            hicp_mom=_clean_opt_float(row.get("hicp_mom")),
            ecb_dfr=round(float(row["ecb_dfr"]), 4),
            fed_funds=_clean_opt_float(row.get("fed_funds")),
            rate_diff=_clean_opt_float(row.get("rate_diff")),
            eur_usd=round(float(row["eur_usd"]), 4),
            eur_usd_mom=_clean_opt_float(row.get("eur_usd_mom")),
            eur_usd_yoy=_clean_opt_float(row.get("eur_usd_yoy")),
        )
        for idx, row in panel.iterrows()
    ]

    latest = panel.iloc[-1]
    snapshot = LatestSnapshot(
        date=panel.index[-1].strftime("%Y-%m-%d"),
        hicp_yoy=round(float(latest["hicp_yoy"]), 4),
        ecb_dfr=round(float(latest["ecb_dfr"]), 4),
        fed_funds=_clean_opt_float(latest.get("fed_funds")),
        rate_diff=_clean_opt_float(latest.get("rate_diff")),
        eur_usd=round(float(latest["eur_usd"]), 4),
    )

    return SeriesResponse(
        data_mode=dataset.data_mode,
        fetched_at=dataset.fetched_at,
        series_sources=dataset.series_sources,
        latest_snapshot=snapshot,
        records=records,
    )


@router.get("/forecast", response_model=ForecastResponse)
def get_forecast(
    target: TargetVariable = Query(default="hicp_yoy"),
    horizon: int = Query(default=6, ge=1, le=12),
    lookback_months: int = Query(default=120, ge=36, le=360),
    sarima_auto: bool = Query(default=True),
    service: MacroDataService = Depends(get_data_service),
) -> ForecastResponse:
    """Fit SARIMA and XGBoost on the macro panel and return h-month forecasts with 95% CIs."""
    dataset = service.get_dataset()
    panel = dataset.panel
    if len(panel) < 36:
        raise HTTPException(status_code=422, detail="Insufficient macro history (< 36 months) to forecast.")

    # Ensure sufficient estimation depth even when chart lookback is 36 months
    train_panel = panel.tail(max(lookback_months, 60)).copy()
    display_panel = panel.tail(lookback_months)

    sarima_res = fit_and_forecast_sarima(
        train_panel[target],
        horizon=horizon,
        target_col=target,
        auto_order=sarima_auto,
    )
    xgb_res = fit_and_forecast_xgb(
        train_panel,
        target_col=target,
        horizon=horizon,
    )

    history = [
        HistoryPointSchema(
            date=idx.strftime("%Y-%m-%d"),
            value=round(float(row[target]), 4),
            hicp_yoy=round(float(row["hicp_yoy"]), 4),
            eur_usd=round(float(row["eur_usd"]), 4),
            ecb_dfr=round(float(row["ecb_dfr"]), 4),
            fed_funds=_clean_opt_float(row.get("fed_funds")),
            rate_diff=_clean_opt_float(row.get("rate_diff")),
        )
        for idx, row in display_panel.iterrows()
    ]

    return ForecastResponse(
        target=target,
        horizon=horizon,
        lookback_months=len(display_panel),
        data_mode=dataset.data_mode,
        fetched_at=dataset.fetched_at,
        latest_actual_date=panel.index[-1].strftime("%Y-%m-%d"),
        latest_actual_value=round(float(panel[target].iloc[-1]), 4),
        history=history,
        sarima=SarimaPayload(
            order=list(sarima_res.order),
            seasonal_order=list(sarima_res.seasonal_order),
            aic=sarima_res.aic,
            forecasts=[ForecastPointSchema(**fc.__dict__) for fc in sarima_res.forecasts],
        ),
        xgboost=XgbPayload(
            calibration_samples=xgb_res.calibration_samples,
            feature_importances=[
                FeatureImportanceSchema(**fi.__dict__) for fi in xgb_res.feature_importances
            ],
            forecasts=[ForecastPointSchema(**fc.__dict__) for fc in xgb_res.forecasts],
        ),
    )


@router.get("/backtest", response_model=BacktestResponse)
def get_backtest(
    target: TargetVariable = Query(default="hicp_yoy"),
    horizon: int = Query(default=1, ge=1, le=6),
    windows: int = Query(default=12, ge=3, le=24),
    lookback_months: int = Query(default=120, ge=60, le=360),
    sarima_auto: bool = Query(default=False),
    service: MacroDataService = Depends(get_data_service),
) -> BacktestResponse:
    """Run expanding-window walk-forward backtest comparing SARIMA and XGBoost."""
    dataset = service.get_dataset()
    train_panel = dataset.panel.tail(lookback_months).copy()

    try:
        result = run_walk_forward_backtest(
            train_panel,
            target_col=target,
            horizon=horizon,
            windows=windows,
            sarima_auto=sarima_auto,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    return BacktestResponse(
        target=target,
        horizon=result.horizon,
        windows_evaluated=result.windows_evaluated,
        data_mode=dataset.data_mode,
        winner_by_rmse=result.winner_by_rmse,
        sarima_metrics=ModelMetricsSchema(**result.sarima_metrics.__dict__),
        xgb_metrics=ModelMetricsSchema(**result.xgb_metrics.__dict__),
        trace=[BacktestPointSchema(**pt.__dict__) for pt in result.trace],
    )
