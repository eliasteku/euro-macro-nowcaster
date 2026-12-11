"""Deterministic offline fallback dataset used only when remote ECB/FRED endpoints fail."""

from __future__ import annotations

import numpy as np
import pandas as pd


def build_fallback_series(start_date: str = "2010-01-01", periods: int = 192) -> dict[str, pd.Series]:
    """Generate a realistic deterministic Eurozone/US macro series bundle for offline resilience."""
    dates = pd.date_range(start=start_date, periods=periods, freq="MS")
    t = np.arange(periods, dtype=float)

    # Smooth regime-like ECB Deposit Facility Rate & Fed Funds Rate paths
    ecb_dfr = np.where(
        t < 48,
        0.50 - 0.01 * t,
        np.where(
            t < 144,
            -0.40 - 0.001 * (t - 48),
            np.where(t < 168, -0.40 + 0.18 * (t - 144), 3.75 - 0.05 * (t - 168)),
        ),
    )
    ecb_dfr = np.round(np.clip(ecb_dfr, -0.5, 4.5), 2)

    fed_funds = np.where(
        t < 72,
        0.15,
        np.where(
            t < 115,
            0.15 + 0.05 * (t - 72),
            np.where(
                t < 145,
                0.10,
                np.where(t < 170, 0.10 + 0.21 * (t - 145), 5.25 - 0.06 * (t - 170)),
            ),
        ),
    )
    fed_funds = np.round(np.clip(fed_funds, 0.05, 5.5), 2)

    # Seasonal + inflation wave HICP index (2015=100 base)
    monthly_infl = (
        0.0014
        + 0.0012 * np.sin(2 * np.pi * t / 12.0)
        + 0.0042 * np.exp(-((t - 150.0) / 14.0) ** 2)
        - 0.00025 * np.maximum(ecb_dfr, 0.0)
    )
    hicp_index = 92.0 * np.exp(np.cumsum(monthly_infl))

    # UIP-inspired EUR/USD trajectory driven by rate differential & slow cycle
    rate_diff = ecb_dfr - fed_funds
    eur_usd = 1.24 + 0.03 * rate_diff + 0.06 * np.sin(2 * np.pi * t / 54.0)
    eur_usd = np.round(np.clip(eur_usd, 0.96, 1.48), 4)

    return {
        "hicp_index": pd.Series(hicp_index, index=dates, name="hicp_index"),
        "ecb_dfr": pd.Series(ecb_dfr, index=dates, name="ecb_dfr"),
        "fed_funds": pd.Series(fed_funds, index=dates, name="fed_funds"),
        "eur_usd": pd.Series(eur_usd, index=dates, name="eur_usd"),
    }
