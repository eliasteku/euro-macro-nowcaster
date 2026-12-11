"""Monthly panel alignment, economic transformations, and leakage-free feature engineering."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

import numpy as np
import pandas as pd

from app.config import settings
from app.data.cache import MacroCache
from app.data.clients import DataFetchError, MacroDataClient
from app.data.fallback_data import build_fallback_series


@dataclass
class MacroDataset:
    """Aligned monthly macroeconomic dataset with provenance metadata."""

    panel: pd.DataFrame
    series_sources: dict[str, str]
    data_mode: str  # "live" | "cache" | "fallback"
    fetched_at: str


def _to_month_start(series: pd.Series, agg: str) -> pd.Series:
    """Aggregate an arbitrary-frequency time series to a canonical Month-Start ('MS') index."""
    cleaned = series.dropna().copy()
    cleaned.index = pd.to_datetime(cleaned.index).to_period("M").to_timestamp(how="start")
    grouped = cleaned.groupby(level=0)
    if agg == "mean":
        out = grouped.mean()
    elif agg == "last":
        out = grouped.last()
    else:
        raise ValueError(f"Unsupported monthly aggregation method: {agg}")
    return out.sort_index()


def align_monthly_panel(
    raw_series: dict[str, pd.Series],
    start_date: str = settings.default_start_date,
) -> pd.DataFrame:
    """Align raw ECB/FRED series to a continuous monthly ('MS') macroeconomic panel."""
    required = {"hicp_index", "ecb_dfr", "eur_usd"}
    missing = required - set(raw_series.keys())
    if missing:
        raise ValueError(f"Cannot build monthly panel; missing required series: {sorted(missing)}")

    hicp_index = _to_month_start(raw_series["hicp_index"], agg="last")
    ecb_dfr_monthly = _to_month_start(raw_series["ecb_dfr"], agg="last")
    eur_usd_monthly = _to_month_start(raw_series["eur_usd"], agg="mean")

    # Build a regular month-start grid spanning the overlapping historical window
    min_date = max(
        pd.Timestamp(start_date).to_period("M").to_timestamp(how="start"),
        hicp_index.index.min(),
        eur_usd_monthly.index.min(),
    )
    max_date = min(hicp_index.index.max(), eur_usd_monthly.index.max())
    if min_date >= max_date:
        raise ValueError(f"Insufficient overlapping history between HICP and EUR/USD ({min_date} to {max_date}).")

    grid = pd.date_range(start=min_date, end=max_date, freq="MS", name="date")
    panel = pd.DataFrame(index=grid)
    panel["hicp_index"] = hicp_index.reindex(grid)
    panel["eur_usd"] = eur_usd_monthly.reindex(grid)

    # Policy rates remain constant between Governing Council / FOMC changes, so forward-fill gaps
    panel["ecb_dfr"] = ecb_dfr_monthly.reindex(grid).ffill().bfill()

    if "fed_funds" in raw_series:
        fed_funds_monthly = _to_month_start(raw_series["fed_funds"], agg="mean")
        panel["fed_funds"] = fed_funds_monthly.reindex(grid).ffill().bfill()
    else:
        panel["fed_funds"] = np.nan

    # Compute HICP YoY % and MoM %; prefer official ECB ANR where available, fill from index YoY
    computed_yoy = (panel["hicp_index"] / panel["hicp_index"].shift(12) - 1.0) * 100.0
    if "hicp_yoy" in raw_series:
        ecb_yoy = _to_month_start(raw_series["hicp_yoy"], agg="last").reindex(grid)
        panel["hicp_yoy"] = ecb_yoy.combine_first(computed_yoy)
    else:
        panel["hicp_yoy"] = computed_yoy

    panel["hicp_mom"] = (panel["hicp_index"] / panel["hicp_index"].shift(1) - 1.0) * 100.0
    panel["eur_usd_mom"] = (panel["eur_usd"] / panel["eur_usd"].shift(1) - 1.0) * 100.0
    panel["eur_usd_yoy"] = (panel["eur_usd"] / panel["eur_usd"].shift(12) - 1.0) * 100.0
    panel["rate_diff"] = panel["ecb_dfr"] - panel["fed_funds"]

    # Drop initial months lacking 12-month YoY transformations
    panel = panel.dropna(subset=["hicp_index", "hicp_yoy", "ecb_dfr", "eur_usd"]).copy()
    return panel


def _compute_feature_frame(panel: pd.DataFrame, target_col: str) -> pd.DataFrame:
    """Create purely backward-looking economic & time-series features known at month t."""
    if target_col not in panel.columns:
        raise ValueError(f"Target column '{target_col}' not found in panel.")

    df = pd.DataFrame(index=panel.index)
    target = panel[target_col]

    # Target persistence & momentum lags (known at month t)
    for lag in (0, 1, 2, 3, 6, 12):
        col_name = "target_t" if lag == 0 else f"target_lag_{lag}"
        df[col_name] = target.shift(lag)

    df["target_diff_1m"] = target - target.shift(1)
    df["target_diff_3m"] = target - target.shift(3)
    df["target_roll_mean_3m"] = target.rolling(3).mean()
    df["target_roll_std_3m"] = target.rolling(3).std().fillna(0.0)
    df["target_roll_mean_12m"] = target.rolling(12).mean()
    df["target_roll_std_12m"] = target.rolling(12).std().fillna(0.0)

    # Monetary policy transmission (ECB Deposit Facility Rate & Fed Funds spread)
    df["ecb_dfr_t"] = panel["ecb_dfr"]
    df["ecb_dfr_lag_3"] = panel["ecb_dfr"].shift(3)
    df["ecb_dfr_lag_6"] = panel["ecb_dfr"].shift(6)
    df["ecb_dfr_lag_12"] = panel["ecb_dfr"].shift(12)
    df["ecb_dfr_chg_3m"] = panel["ecb_dfr"] - panel["ecb_dfr"].shift(3)

    if panel["rate_diff"].notna().any():
        df["rate_diff_t"] = panel["rate_diff"]
        df["rate_diff_lag_3"] = panel["rate_diff"].shift(3)
        df["rate_diff_chg_3m"] = panel["rate_diff"] - panel["rate_diff"].shift(3)

    # Cross-variable macro drivers: FX pass-through & inflation momentum
    df["eur_usd_yoy_t"] = panel["eur_usd_yoy"]
    df["eur_usd_yoy_lag_3"] = panel["eur_usd_yoy"].shift(3)
    df["eur_usd_mom_t"] = panel["eur_usd_mom"]
    df["hicp_yoy_t"] = panel["hicp_yoy"]
    df["hicp_yoy_lag_3"] = panel["hicp_yoy"].shift(3)
    df["hicp_mom_t"] = panel["hicp_mom"]

    # Calendar seasonality (Fourier pair avoids month-boundary discontinuity)
    months = panel.index.month.to_numpy(dtype=float)
    df["month_sin"] = np.sin(2.0 * np.pi * months / 12.0)
    df["month_cos"] = np.cos(2.0 * np.pi * months / 12.0)

    return df


def build_supervised_dataset(
    panel: pd.DataFrame,
    target_col: str,
    horizon: int,
    predict_change: bool = False,
) -> tuple[pd.DataFrame, pd.Series]:
    """Build supervised (X_t, y_{t+h}) dataset with zero look-ahead leakage."""
    if horizon < 1:
        raise ValueError("horizon must be >= 1.")

    features = _compute_feature_frame(panel, target_col=target_col)
    future_target = panel[target_col].shift(-horizon)
    if predict_change:
        y = future_target - panel[target_col]
    else:
        y = future_target

    valid_mask = features.notna().all(axis=1) & y.notna()
    return features.loc[valid_mask].copy(), y.loc[valid_mask].copy()


def build_latest_feature_row(panel: pd.DataFrame, target_col: str) -> pd.DataFrame:
    """Return the single latest valid feature row X_T for out-of-sample forecasting."""
    features = _compute_feature_frame(panel, target_col=target_col)
    valid = features.dropna()
    if valid.empty:
        raise ValueError("Not enough historical rows to construct lag features for forecasting.")
    return valid.iloc[[-1]].copy()


class MacroDataService:
    """Coordinates cached, live ECB/FRED, and fallback macro dataset loading."""

    def __init__(
        self,
        client: MacroDataClient | None = None,
        cache: MacroCache | None = None,
    ) -> None:
        self.client = client or MacroDataClient()
        self.cache = cache or MacroCache(
            cache_dir=settings.cache_dir,
            ttl_seconds=settings.cache_ttl_seconds,
        )

    def get_dataset(
        self,
        force_refresh: bool = False,
        allow_fallback: bool = True,
        start_date: str = settings.default_start_date,
    ) -> MacroDataset:
        """Load aligned macro panel from cache, live ECB/FRED endpoints, or fallback."""
        if not force_refresh:
            cached = self.cache.load()
            if cached is not None:
                return MacroDataset(
                    panel=cached.panel,
                    series_sources=cached.series_sources,
                    data_mode="cache",
                    fetched_at=datetime.fromtimestamp(cached.fetched_at, tz=timezone.utc).isoformat(),
                )

        try:
            raw_series, series_sources = self.client.fetch_macro_bundle(start_date=start_date)
            panel = align_monthly_panel(raw_series, start_date=start_date)
            saved_ts = self.cache.save(panel, series_sources=series_sources, data_mode="live")
            return MacroDataset(
                panel=panel,
                series_sources=series_sources,
                data_mode="live",
                fetched_at=datetime.fromtimestamp(saved_ts, tz=timezone.utc).isoformat(),
            )
        except (DataFetchError, ValueError) as exc:
            if not allow_fallback:
                raise
            fallback_series = build_fallback_series()
            panel = align_monthly_panel(fallback_series, start_date="2010-01-01")
            fallback_sources = {k: f"fallback:{k}" for k in fallback_series}
            return MacroDataset(
                panel=panel,
                series_sources=fallback_sources,
                data_mode="fallback",
                fetched_at=datetime.now(timezone.utc).isoformat(),
            )
