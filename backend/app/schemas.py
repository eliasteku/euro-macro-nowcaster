"""Pydantic schemas for the Eurozone Macro Nowcaster REST API."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

TargetVariable = Literal["hicp_yoy", "eur_usd"]


class HealthResponse(BaseModel):
    """Service health and active macroeconomic dataset metadata."""

    status: str = "ok"
    data_mode: str
    observations: int
    start_date: str
    latest_date: str
    series_sources: dict[str, str]
    fetched_at: str


class MacroRecord(BaseModel):
    """Single monthly macroeconomic observation."""

    date: str
    hicp_index: float
    hicp_yoy: float
    hicp_mom: float | None = None
    ecb_dfr: float
    fed_funds: float | None = None
    rate_diff: float | None = None
    eur_usd: float
    eur_usd_mom: float | None = None
    eur_usd_yoy: float | None = None


class LatestSnapshot(BaseModel):
    """Latest available KPI readings."""

    date: str
    hicp_yoy: float
    ecb_dfr: float
    fed_funds: float | None = None
    rate_diff: float | None = None
    eur_usd: float


class SeriesResponse(BaseModel):
    """Historical aligned macroeconomic panel payload."""

    data_mode: str
    fetched_at: str
    series_sources: dict[str, str]
    latest_snapshot: LatestSnapshot
    records: list[MacroRecord]


class ForecastPointSchema(BaseModel):
    """Single multi-horizon forecast point with 95% confidence bounds."""

    date: str
    horizon: int
    point: float
    ci_lower: float
    ci_upper: float


class SarimaPayload(BaseModel):
    """SARIMA forecast block and diagnostics."""

    order: list[int]
    seasonal_order: list[int]
    aic: float
    forecasts: list[ForecastPointSchema]


class FeatureImportanceSchema(BaseModel):
    """Normalized feature importance entry from XGBoost."""

    feature: str
    importance: float


class XgbPayload(BaseModel):
    """XGBoost forecast block, 95% CIs, and top feature importances."""

    calibration_samples: int
    feature_importances: list[FeatureImportanceSchema]
    forecasts: list[ForecastPointSchema]


class HistoryPointSchema(BaseModel):
    """Historical point tailored for the forecast chart."""

    date: str
    value: float
    hicp_yoy: float
    eur_usd: float
    ecb_dfr: float
    fed_funds: float | None = None
    rate_diff: float | None = None


class ForecastResponse(BaseModel):
    """Combined SARIMA vs. XGBoost forecast response."""

    target: TargetVariable
    horizon: int = Field(..., ge=1, le=12)
    lookback_months: int
    data_mode: str
    fetched_at: str
    latest_actual_date: str
    latest_actual_value: float
    history: list[HistoryPointSchema]
    sarima: SarimaPayload
    xgboost: XgbPayload


class ModelMetricsSchema(BaseModel):
    """Walk-forward backtest error and calibration metrics."""

    rmse: float
    mae: float
    mape: float
    directional_accuracy: float
    ci95_coverage: float


class BacktestPointSchema(BaseModel):
    """Single out-of-sample walk-forward origin comparison."""

    origin_date: str
    target_date: str
    actual: float
    sarima_pred: float
    sarima_ci_lower: float
    sarima_ci_upper: float
    xgb_pred: float
    xgb_ci_lower: float
    xgb_ci_upper: float


class BacktestResponse(BaseModel):
    """Walk-forward evaluation report comparing SARIMA and XGBoost."""

    target: TargetVariable
    horizon: int
    windows_evaluated: int
    data_mode: str
    winner_by_rmse: str
    sarima_metrics: ModelMetricsSchema
    xgb_metrics: ModelMetricsSchema
    trace: list[BacktestPointSchema]
