# Eurozone Inflation & EUR/USD Nowcaster

An interactive macroeconomic nowcasting and model-comparison dashboard built with **FastAPI**, **Pandas**, **statsmodels** (`SARIMAX`), **XGBoost**, and **React (Vite + Tailwind CSS + Recharts)**.

The application ingests live historical **Eurozone HICP inflation**, **ECB Deposit Facility Rate**, **US Effective Federal Funds Rate**, and **EUR/USD spot exchange rate** series directly from public **ECB Data Portal** and **FRED** CSV endpoints (no API keys required), compares **SARIMA** against **Direct Multi-Horizon XGBoost** with **95% confidence intervals**, and evaluates both models via leakage-free **expanding-window walk-forward backtesting**.

## Dashboard Preview

| Editorial Light Theme | Charcoal Dark Theme |
| :---: | :---: |
| ![Eurozone Macro Nowcaster — Light Theme](docs/dashboard-light.png) | ![Eurozone Macro Nowcaster — Dark Theme](docs/dashboard-dark.png) |

---

## Project Structure

```text
sampleproj/
├── README.md
├── .gitignore
├── backend/
│   ├── requirements.txt
│   ├── pyproject.toml
│   ├── app/
│   │   ├── main.py                  # FastAPI application + CORS middleware
│   │   ├── config.py                # Endpoint URLs, TTL cache settings, defaults
│   │   ├── schemas.py               # Pydantic v2 API contracts
│   │   ├── api/
│   │   │   └── routes.py            # /api/health, /api/series, /api/forecast, /api/backtest, /api/refresh
│   │   ├── data/
│   │   │   ├── clients.py           # Public ECB SDMX CSV & FRED fredgraph.csv clients
│   │   │   ├── cache.py             # Disk JSON TTL cache
│   │   │   ├── fallback_data.py     # Deterministic offline fallback snapshot
│   │   │   └── pipeline.py          # Monthly alignment, YoY/spread transforms, zero-leakage lag features
│   │   └── models/
│   │       ├── sarima.py            # statsmodels SARIMAX forecaster + analytical 95% CIs
│   │       ├── xgb_forecaster.py    # Direct multi-horizon XGBoost + conformal 95% CIs
│   │       └── evaluator.py         # Expanding-window walk-forward backtester
│   └── tests/
│       ├── conftest.py
│       ├── test_data_pipeline.py
│       ├── test_models.py
│       ├── test_evaluator.py
│       └── test_api.py
└── frontend/
    ├── package.json
    ├── vite.config.js               # Dev proxy (/api -> http://127.0.0.1:8000)
    ├── tailwind.config.js
    └── src/
        ├── App.jsx
        ├── api/client.js
        ├── utils/formatters.js
        ├── components/
        │   ├── HeaderBar.jsx
        │   ├── ControlPanel.jsx
        │   ├── KpiCards.jsx
        │   ├── ForecastChart.jsx
        │   ├── MacroDriversChart.jsx
        │   ├── ComparisonTable.jsx
        │   └── MethodologyModal.jsx
        └── __tests__/
            └── formatters.test.js
```

---

## Economic & Econometric Methodology

### 1. Public Macroeconomic Data & Alignment

All series are fetched programmatically without API keys and aligned to a canonical **Month-Start (`MS`)** panel:

| Economic Variable | Primary Endpoint (ECB Data Portal CSV) | Fallback / US Benchmark (FRED `fredgraph.csv`) | Monthly Alignment |
| :--- | :--- | :--- | :--- |
| **Eurozone HICP Index** | `ICP/M.U2.N.000000.4.INX` | `CP0000EZ19M086NEST` | Monthly observation |
| **Eurozone HICP YoY (%)** | `ICP/M.U2.N.000000.4.ANR` | Computed from Index: $100 \cdot (I_t / I_{t-12} - 1)$ | Monthly observation |
| **ECB Deposit Facility Rate (%)** | `FM/B.U2.EUR.4F.KR.DFR.LEV` | `ECBDFR` | Month-end rate, forward-filled between Governing Council changes |
| **EUR/USD Exchange Rate** | `EXR/M.USD.EUR.SP00.A` | `DEXUSEU` | Monthly arithmetic mean |
| **US Effective Fed Funds (%)** | — | `FEDFUNDS` | Monthly average |

From these series, the pipeline constructs derived macroeconomic transmission variables:
- **Policy Rate Differential**: $\text{Spread}_t = r^{\text{ECB}}_t - r^{\text{Fed}}_t$ (percentage points)
- **Exchange Rate Momentum**: $\text{EUR/USD MoM}_t$ and $\text{EUR/USD YoY}_t$ (%)
- **Inflation Momentum**: $\text{HICP MoM}_t$ and $\text{HICP YoY}_t$ (%)

---

### 2. Macroeconomic Transmission Channels

1. **Eurozone HICP Inflation (`hicp_yoy`)**:
   - **Phillips-Curve Persistence & Seasonality**: Captures inflation inertia via target lags ($t, t-1, t-2, t-3, t-6, t-12$), rolling 3-month / 12-month means and volatility, and smooth Fourier seasonal terms $(\sin(2\pi m/12), \cos(2\pi m/12))$ for seasonal energy/services/retail cycles.
   - **Monetary Policy Transmission Lags**: ECB rate hikes and cuts act on aggregate demand and inflation with a multi-quarter lag; the feature set includes current and lagged ECB Deposit Facility Rates ($t, t-3, t-6, t-12$) plus 3-month policy changes.
   - **Exchange-Rate Pass-Through**: A weaker euro (negative `eur_usd_yoy`) raises Eurozone import and energy prices in EUR terms, feeding into headline HICP over subsequent quarters.

2. **EUR/USD Exchange Rate (`eur_usd`)**:
   - **Uncovered Interest Parity (UIP) & Rate Spreads**: Widening $\text{Spread}_t = r^{\text{ECB}}_t - r^{\text{Fed}}_t$ and positive 3-month changes in the rate differential support EUR appreciation relative to USD.
   - **Inflation & Momentum Dynamics**: Incorporates Eurozone inflation trajectory, rolling FX volatility, and multi-horizon mean-reversion / trend features.

---

### 3. Forecasting Models & 95% Confidence Intervals

#### SARIMA (`statsmodels.tsa.statespace.SARIMAX`)
- Serves as the classical **univariate seasonal econometric benchmark**:
  $$\Phi_P(B^{12})\,\phi_p(B)\,(1 - B)^d (1 - B^{12})^D y_t = \Theta_Q(B^{12})\,\theta_q(B)\,\varepsilon_t$$
- Supports fixed baseline orders or **AIC-guided candidate selection** (`sarima_auto=true`).
- Produces analytical Gaussian **95% confidence intervals** from the Kalman state-space forecast error variance (`get_forecast(steps=h).conf_int(alpha=0.05)`).

#### Direct Multi-Horizon XGBoost (`xgboost.XGBRegressor`)
- Rather than iterating 1-step forecasts recursively (which requires forecasting exogenous policy rates and FX paths simultaneously), we train **one regularized `XGBRegressor` per horizon** $h \in \{1, \dots, H\}$ mapping strictly backward-looking features $X_t$ to $y_{t+h}$.
- For non-stationary **EUR/USD levels**, XGBoost predicts the $h$-month change $\Delta_h y_t = y_{t+h} - y_t$ and reconstructs $\hat{y}_{T+h|T} = y_T + \widehat{\Delta_h y_T}$ so tree leaves extrapolate cleanly beyond historical price ranges.
- **Conformalized 95% Confidence Intervals**:
  - For each horizon $h$, expanding-window out-of-sample calibration residuals $r_{i,h} = |y_{i+h} - \hat{y}_{i+h|i}|$ are collected.
  - The finite-sample conformal quantile at level $\lceil (m + 1)(1 - \alpha) \rceil / m$ ($\alpha = 0.05$) defines the symmetric half-width around the point forecast, enforced monotonically non-decreasing across $h = 1 \dots H$ so uncertainty widens naturally with forecast horizon.

---

### 4. Walk-Forward Backtest Protocol

To prevent look-ahead bias, `/api/backtest` executes an **expanding-window walk-forward evaluation**:
- At each historical origin $t_k$, the pipeline slices the panel strictly at $\le t_k$, refits both SARIMA and XGBoost, forecasts $h$ months ahead, and compares against realized $y_{t_k + h}$.
- Reports **RMSE**, **MAE**, **MAPE (%)**, **Directional Accuracy (%)**, and **95% CI Empirical Coverage (%)** (the share of realized out-of-sample outcomes falling inside each model's 95% interval).

---

## Setup & Running Locally

### 1. Backend (FastAPI)

```bash
cd backend
python3 -m venv .venv        # or: uv venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# Run backend unit & API tests
pytest -v

# Start FastAPI server on http://127.0.0.1:8000
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### 2. Frontend (React + Vite + Tailwind)

```bash
cd frontend
npm install

# Run frontend formatter unit tests & production build check
npm test
npm run build

# Start Vite dev server on http://127.0.0.1:5173 (proxies /api/* to port 8000)
npm run dev
```

Open `http://127.0.0.1:5173` in your browser.

---

## REST API Reference

- `GET /api/health` — Service status, active data provenance (`live` / `cache` / `fallback`), observation range.
- `POST /api/refresh` — Bypass local TTL cache and re-fetch ECB/FRED public endpoints.
- `GET /api/series?months=120` — Aligned monthly historical panel and latest KPI snapshot.
- `GET /api/forecast?target=hicp_yoy&horizon=6&lookback_months=120&sarima_auto=true` — Historical tail, SARIMA & XGBoost multi-horizon forecasts with 95% CIs, and XGBoost feature importances.
- `GET /api/backtest?target=hicp_yoy&horizon=1&windows=12&lookback_months=120` — Expanding-window walk-forward accuracy & coverage comparison.
