"""Shared fixtures and synthetic ECB/FRED CSV generators for tests."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest


def make_synthetic_macro_series(periods: int = 72, start: str = "2020-01-01") -> dict[str, pd.Series]:
    """Generate deterministic monthly & daily synthetic macro series for tests."""
    months = pd.date_range(start=start, periods=periods, freq="MS")
    t = np.arange(periods, dtype=float)

    hicp_index = 105.0 * np.exp(np.cumsum(0.002 + 0.001 * np.sin(2 * np.pi * t / 12.0)))
    hicp_s = pd.Series(hicp_index, index=months, name="hicp_index")

    # Daily-like business day series for ECBDFR and DEXUSEU on a subset of months
    bdays = pd.date_range(start=months[0], end=months[-1] + pd.offsets.MonthEnd(0), freq="B")
    bt = np.linspace(0, periods - 1, len(bdays))
    ecb_dfr_vals = np.round(np.where(bt < periods / 2, -0.5, 3.5), 2)
    ecb_dfr_s = pd.Series(ecb_dfr_vals, index=bdays, name="ecb_dfr")

    eur_usd_vals = np.round(1.10 + 0.04 * np.sin(2 * np.pi * t / 24.0), 4)
    eur_usd_s = pd.Series(eur_usd_vals, index=months, name="eur_usd")

    fed_funds_vals = np.round(np.where(t < periods / 2, 0.25, 4.75), 2)
    fed_funds_s = pd.Series(fed_funds_vals, index=months, name="fed_funds")

    return {
        "hicp_index": hicp_s,
        "ecb_dfr": ecb_dfr_s,
        "eur_usd": eur_usd_s,
        "fed_funds": fed_funds_s,
    }


def to_fred_csv(series: pd.Series, date_col: str = "observation_date") -> str:
    """Render a Series into FRED `fredgraph.csv` text."""
    lines = [f"{date_col},{series.name}"]
    for dt, val in series.items():
        lines.append(f"{pd.Timestamp(dt).strftime('%Y-%m-%d')},{val}")
    return "\n".join(lines) + "\n"


def to_ecb_csv(series: pd.Series, monthly_period: bool = True) -> str:
    """Render a Series into ECB Data Portal `format=csvdata` text."""
    lines = ["KEY,FREQ,TIME_PERIOD,OBS_VALUE"]
    fmt = "%Y-%m" if monthly_period else "%Y-%m-%d"
    freq = "M" if monthly_period else "B"
    for dt, val in series.items():
        lines.append(f"TEST,{freq},{pd.Timestamp(dt).strftime(fmt)},{val}")
    return "\n".join(lines) + "\n"


@pytest.fixture
def synthetic_raw_series() -> dict[str, pd.Series]:
    """Provide deterministic synthetic macro series for pipeline tests."""
    return make_synthetic_macro_series()
