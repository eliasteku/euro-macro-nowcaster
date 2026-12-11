import { describe, expect, it } from "vitest";
import {
  buildForecastChartData,
  formatMonthShort,
  formatTargetSignedDelta,
  formatTargetValue,
  humanizeFeatureName,
} from "../utils/formatters";

describe("formatters", () => {
  it("formats target values for HICP YoY and EUR/USD", () => {
    expect(formatTargetValue(2.416, "hicp_yoy")).toBe("2.42%");
    expect(formatTargetValue(1.08426, "eur_usd")).toBe("1.0843");
    expect(formatTargetValue(null, "hicp_yoy")).toBe("—");
  });

  it("formats signed spreads and month labels cleanly", () => {
    expect(formatTargetSignedDelta(0.15, "hicp_yoy")).toBe("+0.15 pp");
    expect(formatTargetSignedDelta(-0.0125, "eur_usd")).toBe("-0.0125");
    expect(formatMonthShort("2025-12-01")).toBe("Dec 2025");
  });

  it("humanizes known XGBoost lag feature names", () => {
    expect(humanizeFeatureName("ecb_dfr_lag_6")).toBe("ECB Deposit Rate (t-6m)");
    expect(humanizeFeatureName("rate_diff_t")).toBe("ECB–Fed Rate Spread (t)");
  });

  it("merges history and forecasts with seamless origin anchor", () => {
    const mockPayload = {
      history: [
        { date: "2025-11-01", value: 2.1 },
        { date: "2025-12-01", value: 2.2 },
      ],
      sarima: {
        forecasts: [
          { date: "2026-01-01", horizon: 1, point: 2.3, ci_lower: 1.9, ci_upper: 2.7 },
        ],
      },
      xgboost: {
        forecasts: [
          { date: "2026-01-01", horizon: 1, point: 2.25, ci_lower: 1.85, ci_upper: 2.65 },
        ],
      },
    };

    const rows = buildForecastChartData(mockPayload);
    expect(rows).toHaveLength(3);

    // Anchor row bridges actuals and forecasts
    expect(rows[1].actual).toBe(2.2);
    expect(rows[1].sarimaPoint).toBe(2.2);
    expect(rows[1].xgbPoint).toBe(2.2);
    expect(rows[1].isForecast).toBe(false);

    // Forecast row holds both point estimates and [lower, upper] CI bands
    expect(rows[2].actual).toBeNull();
    expect(rows[2].sarimaBand).toEqual([1.9, 2.7]);
    expect(rows[2].xgbBand).toEqual([1.85, 2.65]);
    expect(rows[2].isForecast).toBe(true);
  });
});
