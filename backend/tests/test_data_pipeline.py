"""Unit tests for FRED/ECB CSV ingestion, caching, alignment, and lag features."""

from __future__ import annotations

from pathlib import Path

import httpx
import numpy as np
import pandas as pd
import pytest

from app.data.cache import MacroCache
from app.data.clients import DataFetchError, MacroDataClient, parse_ecb_csv, parse_fred_csv
from app.data.pipeline import (
    MacroDataService,
    align_monthly_panel,
    build_latest_feature_row,
    build_supervised_dataset,
)
from tests.conftest import make_synthetic_macro_series, to_ecb_csv, to_fred_csv


def test_parse_fred_csv_handles_missing_dots_and_legacy_date_header() -> None:
    csv_payload = (
        "DATE,DEXUSEU\n"
        "2024-01-02,1.0950\n"
        "2024-01-03,.\n"
        "2024-01-01,1.1020\n"
    )
    series = parse_fred_csv(csv_payload, series_id="DEXUSEU")
    assert list(series.index) == [pd.Timestamp("2024-01-01"), pd.Timestamp("2024-01-02")]
    assert series.iloc[0] == pytest.approx(1.1020)
    assert series.iloc[1] == pytest.approx(1.0950)


def test_parse_fred_csv_supports_observation_date_and_errors_on_empty() -> None:
    csv_payload = "observation_date,ECBDFR\n2024-06-12,3.75\n2024-09-18,3.50\n"
    series = parse_fred_csv(csv_payload, series_id="ECBDFR")
    assert len(series) == 2
    assert series.iloc[-1] == pytest.approx(3.50)

    with pytest.raises(DataFetchError):
        parse_fred_csv("", series_id="ECBDFR")


def test_parse_ecb_csv_parses_monthly_and_daily_periods() -> None:
    monthly_csv = "KEY,TIME_PERIOD,OBS_VALUE\nICP.M,2024-01,124.2\nICP.M,2024-02,124.9\n"
    m_series = parse_ecb_csv(monthly_csv, series_name="hicp_index")
    assert list(m_series.index) == [pd.Timestamp("2024-01-01"), pd.Timestamp("2024-02-01")]
    assert m_series.iloc[1] == pytest.approx(124.9)

    daily_csv = "KEY,TIME_PERIOD,OBS_VALUE\nFM.B,2024-06-12,3.75\n"
    d_series = parse_ecb_csv(daily_csv, series_name="ecb_dfr")
    assert d_series.index[0] == pd.Timestamp("2024-06-12")

    with pytest.raises(DataFetchError):
        parse_ecb_csv("FOO,BAR\n1,2\n", series_name="bad")


def test_client_fetches_ecb_primary_and_fred_fedfunds() -> None:
    raw = make_synthetic_macro_series(periods=36)
    yoy_s = ((raw["hicp_index"] / raw["hicp_index"].shift(12) - 1.0) * 100.0).dropna()
    yoy_s.name = "hicp_yoy"

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if "data-api.ecb.europa.eu" in url:
            if "4.INX" in url:
                return httpx.Response(200, text=to_ecb_csv(raw["hicp_index"], monthly_period=True))
            if "4.ANR" in url:
                return httpx.Response(200, text=to_ecb_csv(yoy_s, monthly_period=True))
            if "KR.DFR.LEV" in url:
                return httpx.Response(200, text=to_ecb_csv(raw["ecb_dfr"], monthly_period=False))
            if "EXR/M.USD.EUR" in url:
                return httpx.Response(200, text=to_ecb_csv(raw["eur_usd"], monthly_period=True))
        if "fred.stlouisfed.org" in url and request.url.params.get("id") == "FEDFUNDS":
            ff = raw["fed_funds"].copy()
            ff.name = "FEDFUNDS"
            return httpx.Response(200, text=to_fred_csv(ff))
        return httpx.Response(404, text="Not found")

    http_client = httpx.Client(transport=httpx.MockTransport(handler))
    client = MacroDataClient(http_client=http_client)
    bundle, sources = client.fetch_macro_bundle(start_date="2020-01-01")

    assert set(bundle.keys()) == {"hicp_index", "hicp_yoy", "ecb_dfr", "eur_usd", "fed_funds"}
    assert sources["hicp_index"].startswith("ecb:")
    assert sources["eur_usd"].startswith("ecb:")
    assert sources["fed_funds"] == "fred:FEDFUNDS"


def test_client_falls_back_to_fred_when_ecb_unavailable() -> None:
    raw = make_synthetic_macro_series(periods=36)

    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if "data-api.ecb.europa.eu" in url:
            return httpx.Response(503, text="ECB temporarily unavailable")
        if "fred.stlouisfed.org" in url:
            series_id = request.url.params.get("id")
            mapping = {
                "CP0000EZ19M086NEST": raw["hicp_index"],
                "ECBDFR": raw["ecb_dfr"],
                "DEXUSEU": raw["eur_usd"],
                "FEDFUNDS": raw["fed_funds"],
            }
            if series_id in mapping:
                s = mapping[series_id].copy()
                s.name = series_id
                return httpx.Response(200, text=to_fred_csv(s))
        return httpx.Response(404, text="Unknown")

    http_client = httpx.Client(transport=httpx.MockTransport(handler))
    client = MacroDataClient(http_client=http_client)
    bundle, sources = client.fetch_macro_bundle(start_date="2020-01-01")

    assert set(bundle.keys()) == {"hicp_index", "ecb_dfr", "eur_usd", "fed_funds"}
    assert sources["hicp_index"] == "fred:CP0000EZ19M086NEST"
    assert sources["ecb_dfr"] == "fred:ECBDFR"
    assert sources["eur_usd"] == "fred:DEXUSEU"
    assert sources["fed_funds"] == "fred:FEDFUNDS"


def test_align_monthly_panel_computes_yoy_and_rate_differential(
    synthetic_raw_series: dict[str, pd.Series],
) -> None:
    panel = align_monthly_panel(synthetic_raw_series, start_date="2020-01-01")

    # 72 months total minus first 12 months needed for YoY = 60 months
    assert len(panel) == 60
    assert panel.index.freqstr == "MS"
    expected_cols = {
        "hicp_index",
        "hicp_yoy",
        "hicp_mom",
        "ecb_dfr",
        "fed_funds",
        "rate_diff",
        "eur_usd",
        "eur_usd_mom",
        "eur_usd_yoy",
    }
    assert expected_cols.issubset(set(panel.columns))
    assert np.allclose(panel["rate_diff"], panel["ecb_dfr"] - panel["fed_funds"])
    assert panel.isna().sum().sum() == 0


def test_feature_pipeline_has_zero_lookahead_leakage(
    synthetic_raw_series: dict[str, pd.Series],
) -> None:
    panel = align_monthly_panel(synthetic_raw_series, start_date="2020-01-01")
    X_full, y_full = build_supervised_dataset(panel, target_col="hicp_yoy", horizon=3)

    # Perturb the final 3 months of the panel and verify earlier feature rows remain identical
    perturbed = panel.copy()
    perturbed.iloc[-3:, perturbed.columns.get_loc("hicp_yoy")] = 99.0
    perturbed.iloc[-3:, perturbed.columns.get_loc("eur_usd")] = 2.50

    X_perturbed, _ = build_supervised_dataset(perturbed, target_col="hicp_yoy", horizon=3)
    # All rows strictly before the perturbed slice (-3 months) must match identically
    cutoff = panel.index[-4]
    pd.testing.assert_frame_equal(X_full.loc[:cutoff], X_perturbed.loc[:cutoff])

    # Verify target alignment: y at index t equals panel[target_col] at t + horizon
    sample_idx = X_full.index[0]
    expected_target = panel.loc[sample_idx + pd.DateOffset(months=3), "hicp_yoy"]
    assert y_full.loc[sample_idx] == pytest.approx(expected_target)

    latest_row = build_latest_feature_row(panel, target_col="eur_usd")
    assert latest_row.index[0] == panel.index[-1]
    assert latest_row.isna().sum().sum() == 0


def test_macro_data_service_cache_and_fallback(tmp_path: Path) -> None:
    raw = make_synthetic_macro_series(periods=48)

    def ok_handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if "data-api.ecb.europa.eu" in url:
            return httpx.Response(503, text="down")
        sid = request.url.params.get("id")
        mapping = {
            "CP0000EZ19M086NEST": raw["hicp_index"],
            "ECBDFR": raw["ecb_dfr"],
            "DEXUSEU": raw["eur_usd"],
            "FEDFUNDS": raw["fed_funds"],
        }
        if sid in mapping:
            s = mapping[sid].copy()
            s.name = sid
            return httpx.Response(200, text=to_fred_csv(s))
        return httpx.Response(404)

    cache = MacroCache(cache_dir=tmp_path, ttl_seconds=3600)
    client = MacroDataClient(http_client=httpx.Client(transport=httpx.MockTransport(ok_handler)))
    service = MacroDataService(client=client, cache=cache)

    ds_live = service.get_dataset(force_refresh=False, allow_fallback=False, start_date="2020-01-01")
    assert ds_live.data_mode == "live"
    assert len(ds_live.panel) == 36

    # Second read uses TTL cache without hitting HTTP
    failing_client = MacroDataClient(
        http_client=httpx.Client(transport=httpx.MockTransport(lambda _: httpx.Response(500)))
    )
    cached_service = MacroDataService(client=failing_client, cache=cache)
    ds_cached = cached_service.get_dataset(force_refresh=False, allow_fallback=False)
    assert ds_cached.data_mode == "cache"
    assert len(ds_cached.panel) == 36

    # Bypassing cache when offline raises if allow_fallback=False, else returns fallback snapshot
    with pytest.raises(DataFetchError):
        cached_service.get_dataset(force_refresh=True, allow_fallback=False)

    ds_fallback = cached_service.get_dataset(force_refresh=True, allow_fallback=True)
    assert ds_fallback.data_mode == "fallback"
    assert len(ds_fallback.panel) > 100
