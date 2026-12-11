"""Public HTTP clients and parsers for FRED and ECB SDMX CSV endpoints."""

from __future__ import annotations

import io
import logging
from dataclasses import dataclass
from typing import Callable

import httpx
import pandas as pd

from app.config import settings

logger = logging.getLogger(__name__)


class DataFetchError(RuntimeError):
    """Raised when a remote macroeconomic series cannot be retrieved or parsed."""


@dataclass(frozen=True)
class SeriesSpec:
    """Definition of a macro series with optional ECB and FRED identifiers."""

    key: str
    ecb_dataflow: str | None = None
    ecb_series_key: str | None = None
    fred_id: str | None = None


MACRO_SERIES_SPECS: dict[str, SeriesSpec] = {
    "hicp_index": SeriesSpec(
        key="hicp_index",
        ecb_dataflow="ICP",
        ecb_series_key="M.U2.N.000000.4.INX",
        fred_id="CP0000EZ19M086NEST",
    ),
    "hicp_yoy": SeriesSpec(
        key="hicp_yoy",
        ecb_dataflow="ICP",
        ecb_series_key="M.U2.N.000000.4.ANR",
        fred_id=None,
    ),
    "ecb_dfr": SeriesSpec(
        key="ecb_dfr",
        ecb_dataflow="FM",
        ecb_series_key="B.U2.EUR.4F.KR.DFR.LEV",
        fred_id="ECBDFR",
    ),
    "eur_usd": SeriesSpec(
        key="eur_usd",
        ecb_dataflow="EXR",
        ecb_series_key="M.USD.EUR.SP00.A",
        fred_id="DEXUSEU",
    ),
    "fed_funds": SeriesSpec(
        key="fed_funds",
        ecb_dataflow=None,
        ecb_series_key=None,
        fred_id="FEDFUNDS",
    ),
}


def _clean_numeric_series(dates: pd.Series, values: pd.Series, name: str) -> pd.Series:
    """Convert raw date and value columns into a sorted, NaN-free float Series."""
    parsed_dates = pd.to_datetime(dates, format="mixed", errors="coerce")
    numeric_values = pd.to_numeric(values.replace(".", pd.NA), errors="coerce")

    df = pd.DataFrame({"date": parsed_dates, "value": numeric_values}).dropna()
    if df.empty:
        raise DataFetchError(f"Parsed series '{name}' contains no valid observations.")

    df = df.sort_values("date").drop_duplicates(subset=["date"], keep="last")
    series = pd.Series(df["value"].to_numpy(dtype=float), index=pd.DatetimeIndex(df["date"]), name=name)
    return series


def parse_fred_csv(csv_text: str, series_id: str) -> pd.Series:
    """Parse a FRED `fredgraph.csv` CSV response into a clean DatetimeIndex Series."""
    if not csv_text or not csv_text.strip():
        raise DataFetchError(f"Empty CSV payload received from FRED for '{series_id}'.")

    df = pd.read_csv(io.StringIO(csv_text))
    if df.shape[1] < 2:
        raise DataFetchError(f"Unexpected FRED CSV format for '{series_id}': columns={list(df.columns)}")

    date_col = "observation_date" if "observation_date" in df.columns else (
        "DATE" if "DATE" in df.columns else df.columns[0]
    )
    value_col = series_id if series_id in df.columns else df.columns[1]
    return _clean_numeric_series(df[date_col], df[value_col], name=series_id)


def parse_ecb_csv(csv_text: str, series_name: str = "ecb_series") -> pd.Series:
    """Parse an ECB Data Portal `format=csvdata` response into a clean Series."""
    if not csv_text or not csv_text.strip():
        raise DataFetchError(f"Empty CSV payload received from ECB for '{series_name}'.")

    df = pd.read_csv(io.StringIO(csv_text))
    if "TIME_PERIOD" not in df.columns or "OBS_VALUE" not in df.columns:
        raise DataFetchError(
            f"Unexpected ECB CSV columns for '{series_name}': {list(df.columns)}"
        )

    return _clean_numeric_series(df["TIME_PERIOD"], df["OBS_VALUE"], name=series_name)


class MacroDataClient:
    """Fetches public macro series from ECB Data Portal and FRED CSV endpoints."""

    def __init__(
        self,
        http_client: httpx.Client | None = None,
        fred_base_url: str = settings.fred_base_url,
        ecb_base_url: str = settings.ecb_base_url,
        timeout_seconds: float = settings.http_timeout_seconds,
    ) -> None:
        self._external_client = http_client
        self.fred_base_url = fred_base_url.rstrip("/")
        self.ecb_base_url = ecb_base_url.rstrip("/")
        self.timeout_seconds = timeout_seconds

    def _get_text(self, url: str, params: dict[str, str] | None = None) -> str:
        """Execute an HTTP GET request and return response text, raising DataFetchError on failure."""
        headers = {"Accept": "text/csv, */*"}
        try:
            if self._external_client is not None:
                response = self._external_client.get(url, params=params, headers=headers)
            else:
                with httpx.Client(timeout=self.timeout_seconds, follow_redirects=True) as client:
                    response = client.get(url, params=params, headers=headers)
            response.raise_for_status()
            return response.text
        except httpx.HTTPError as exc:
            raise DataFetchError(f"HTTP error fetching {url}: {exc}") from exc

    def fetch_fred_series(self, series_id: str, start_date: str | None = None) -> pd.Series:
        """Fetch a single series from FRED's public `fredgraph.csv` endpoint (no API key required)."""
        params: dict[str, str] = {"id": series_id}
        if start_date:
            params["cosd"] = start_date
        text = self._get_text(self.fred_base_url, params=params)
        return parse_fred_csv(text, series_id=series_id)

    def fetch_ecb_series(
        self,
        dataflow: str,
        series_key: str,
        start_period: str | None = None,
        name: str | None = None,
    ) -> pd.Series:
        """Fetch a single series from ECB Data Portal SDMX REST API in CSV format."""
        url = f"{self.ecb_base_url}/{dataflow}/{series_key}"
        params: dict[str, str] = {"format": "csvdata"}
        if start_period:
            params["startPeriod"] = start_period[:7]  # YYYY-MM works across monthly & daily ECB endpoints
        text = self._get_text(url, params=params)
        return parse_ecb_csv(text, series_name=name or f"{dataflow}/{series_key}")

    def _fetch_with_fallback(
        self,
        spec: SeriesSpec,
        start_date: str,
    ) -> tuple[pd.Series, str]:
        """Try ECB primary endpoint first (when configured), falling back to FRED if needed."""
        attempts: list[tuple[str, Callable[[], pd.Series]]] = []
        if spec.ecb_dataflow and spec.ecb_series_key:
            attempts.append(
                (
                    f"ecb:{spec.ecb_dataflow}/{spec.ecb_series_key}",
                    lambda: self.fetch_ecb_series(
                        spec.ecb_dataflow,  # type: ignore[arg-type]
                        spec.ecb_series_key,  # type: ignore[arg-type]
                        start_period=start_date,
                        name=spec.key,
                    ),
                )
            )
        if spec.fred_id:
            attempts.append(
                (
                    f"fred:{spec.fred_id}",
                    lambda: self.fetch_fred_series(spec.fred_id, start_date=start_date),  # type: ignore[arg-type]
                )
            )

        errors: list[str] = []
        for source_label, fetcher in attempts:
            try:
                series = fetcher()
                series.name = spec.key
                return series, source_label
            except DataFetchError as exc:
                logger.warning("Failed fetching %s from %s: %s", spec.key, source_label, exc)
                errors.append(f"{source_label}: {exc}")

        raise DataFetchError(f"All sources failed for '{spec.key}': {'; '.join(errors)}")

    def fetch_macro_bundle(
        self,
        start_date: str = settings.default_start_date,
    ) -> tuple[dict[str, pd.Series], dict[str, str]]:
        """Fetch all configured macro series, returning series dict and per-series source metadata."""
        series_map: dict[str, pd.Series] = {}
        sources: dict[str, str] = {}

        for key, spec in MACRO_SERIES_SPECS.items():
            try:
                series, source_label = self._fetch_with_fallback(spec, start_date=start_date)
                series_map[key] = series
                sources[key] = source_label
            except DataFetchError as exc:
                # `hicp_yoy` can be derived directly from `hicp_index`, and `fed_funds` is optional enrichment
                if key in {"hicp_yoy", "fed_funds"}:
                    logger.warning("Optional/derivable series '%s' unavailable: %s", key, exc)
                    continue
                raise

        return series_map, sources
