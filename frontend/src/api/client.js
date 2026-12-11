const API_BASE = import.meta.env.VITE_API_BASE_URL || "";

async function requestJson(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  });

  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const errBody = await response.json();
      if (errBody?.detail) {
        detail = typeof errBody.detail === "string" ? errBody.detail : JSON.stringify(errBody.detail);
      }
    } catch {
      // Ignore JSON parse failures on non-JSON error responses
    }
    throw new Error(detail);
  }

  return response.json();
}

export function fetchSeries(months = 120) {
  return requestJson(`/api/series?months=${encodeURIComponent(months)}`);
}

export function fetchForecast({
  target = "hicp_yoy",
  horizon = 6,
  lookbackMonths = 120,
  sarimaAuto = true,
}) {
  const params = new URLSearchParams({
    target,
    horizon: String(horizon),
    lookback_months: String(lookbackMonths),
    sarima_auto: String(sarimaAuto),
  });
  return requestJson(`/api/forecast?${params.toString()}`);
}

export function fetchBacktest({
  target = "hicp_yoy",
  horizon = 1,
  windows = 12,
  lookbackMonths = 120,
  sarimaAuto = false,
}) {
  const params = new URLSearchParams({
    target,
    horizon: String(horizon),
    windows: String(windows),
    lookback_months: String(lookbackMonths),
    sarima_auto: String(sarimaAuto),
  });
  return requestJson(`/api/backtest?${params.toString()}`);
}

export function refreshMacroData() {
  return requestJson("/api/refresh", { method: "POST" });
}
