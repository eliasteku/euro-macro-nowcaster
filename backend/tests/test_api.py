"""API integration tests for FastAPI routes and CORS middleware."""

from __future__ import annotations

from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from app.api.routes import get_data_service
from app.data.cache import MacroCache
from app.data.clients import MacroDataClient
from app.data.fallback_data import build_fallback_series
from app.data.pipeline import MacroDataService
from app.main import create_app
from tests.conftest import to_ecb_csv, to_fred_csv


@pytest.fixture
def api_client(tmp_path: Path) -> TestClient:
    """Create a FastAPI TestClient wired to deterministic mocked ECB/FRED HTTP endpoints."""
    raw = build_fallback_series(start_date="2015-01-01", periods=108)

    def mock_handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if "data-api.ecb.europa.eu" in url:
            if "4.INX" in url:
                return httpx.Response(200, text=to_ecb_csv(raw["hicp_index"], monthly_period=True))
            if "KR.DFR.LEV" in url:
                return httpx.Response(200, text=to_ecb_csv(raw["ecb_dfr"], monthly_period=False))
            if "EXR/M.USD.EUR" in url:
                return httpx.Response(200, text=to_ecb_csv(raw["eur_usd"], monthly_period=True))
            return httpx.Response(404, text="not used")
        if "fred.stlouisfed.org" in url and request.url.params.get("id") == "FEDFUNDS":
            ff = raw["fed_funds"].copy()
            ff.name = "FEDFUNDS"
            return httpx.Response(200, text=to_fred_csv(ff))
        return httpx.Response(404, text="not found")

    http_client = httpx.Client(transport=httpx.MockTransport(mock_handler))
    service = MacroDataService(
        client=MacroDataClient(http_client=http_client),
        cache=MacroCache(cache_dir=tmp_path, ttl_seconds=3600),
    )

    app = create_app()
    app.dependency_overrides[get_data_service] = lambda: service
    return TestClient(app)


def test_health_and_cors_headers(api_client: TestClient) -> None:
    resp = api_client.get("/api/health", headers={"Origin": "http://localhost:5173"})
    assert resp.status_code == 200
    assert resp.headers.get("access-control-allow-origin") == "http://localhost:5173"

    body = resp.json()
    assert body["status"] == "ok"
    assert body["data_mode"] == "live"
    assert body["observations"] == 96
    assert "hicp_index" in body["series_sources"]


def test_series_endpoint(api_client: TestClient) -> None:
    resp = api_client.get("/api/series?months=24")
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["records"]) == 24
    assert "latest_snapshot" in body
    assert body["latest_snapshot"]["date"] == body["records"][-1]["date"]


@pytest.mark.parametrize("target,horizon", [("hicp_yoy", 6), ("eur_usd", 4)])
def test_forecast_endpoint(api_client: TestClient, target: str, horizon: int) -> None:
    resp = api_client.get(
        f"/api/forecast?target={target}&horizon={horizon}&lookback_months=72&sarima_auto=true"
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["target"] == target
    assert body["horizon"] == horizon
    assert len(body["history"]) == 72
    assert len(body["sarima"]["forecasts"]) == horizon
    assert len(body["xgboost"]["forecasts"]) == horizon
    assert len(body["xgboost"]["feature_importances"]) > 0

    for fc in body["sarima"]["forecasts"] + body["xgboost"]["forecasts"]:
        assert fc["ci_lower"] <= fc["point"] <= fc["ci_upper"]


def test_backtest_endpoint(api_client: TestClient) -> None:
    resp = api_client.get("/api/backtest?target=hicp_yoy&horizon=1&windows=4&lookback_months=96")
    assert resp.status_code == 200
    body = resp.json()
    assert body["windows_evaluated"] == 4
    assert body["winner_by_rmse"] in {"sarima", "xgboost"}
    assert len(body["trace"]) == 4
    for model_key in ("sarima_metrics", "xgb_metrics"):
        assert body[model_key]["rmse"] >= 0
        assert body[model_key]["mae"] >= 0
        assert body[model_key]["mape"] >= 0


def test_refresh_and_validation_errors(api_client: TestClient) -> None:
    # Populate cache first, then force refresh
    api_client.get("/api/health")
    refresh_resp = api_client.post("/api/refresh")
    assert refresh_resp.status_code == 200
    assert refresh_resp.json()["data_mode"] == "live"

    bad_target = api_client.get("/api/forecast?target=unknown_metric")
    assert bad_target.status_code == 422

    bad_horizon = api_client.get("/api/forecast?horizon=24")
    assert bad_horizon.status_code == 422
