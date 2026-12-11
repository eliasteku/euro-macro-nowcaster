const MONTH_NAMES = [
  "Jan",
  "Feb",
  "Mar",
  "Apr",
  "May",
  "Jun",
  "Jul",
  "Aug",
  "Sep",
  "Oct",
  "Nov",
  "Dec",
];

const FEATURE_LABELS = {
  target_t: "Target Level (t)",
  target_lag_1: "Target Lag (t-1m)",
  target_lag_2: "Target Lag (t-2m)",
  target_lag_3: "Target Lag (t-3m)",
  target_lag_6: "Target Lag (t-6m)",
  target_lag_12: "Target Lag (t-12m)",
  target_diff_1m: "1M Target Momentum",
  target_diff_3m: "3M Target Momentum",
  target_roll_mean_3m: "3M Rolling Mean",
  target_roll_std_3m: "3M Rolling Volatility",
  target_roll_mean_12m: "12M Rolling Mean",
  target_roll_std_12m: "12M Rolling Volatility",
  ecb_dfr_t: "ECB Deposit Rate (t)",
  ecb_dfr_lag_3: "ECB Deposit Rate (t-3m)",
  ecb_dfr_lag_6: "ECB Deposit Rate (t-6m)",
  ecb_dfr_lag_12: "ECB Deposit Rate (t-12m)",
  ecb_dfr_chg_3m: "ECB Policy 3M Change",
  rate_diff_t: "ECB–Fed Rate Spread (t)",
  rate_diff_lag_3: "ECB–Fed Spread (t-3m)",
  rate_diff_chg_3m: "Rate Spread 3M Change",
  eur_usd_yoy_t: "EUR/USD YoY % (t)",
  eur_usd_yoy_lag_3: "EUR/USD YoY % (t-3m)",
  eur_usd_mom_t: "EUR/USD MoM % (t)",
  hicp_yoy_t: "Eurozone HICP YoY % (t)",
  hicp_yoy_lag_3: "Eurozone HICP YoY % (t-3m)",
  hicp_mom_t: "Eurozone HICP MoM % (t)",
  month_sin: "Calendar Seasonality (sin)",
  month_cos: "Calendar Seasonality (cos)",
};

export function formatMonthShort(isoDate) {
  if (!isoDate) return "";
  const [year, month] = isoDate.split("-");
  const idx = Number(month) - 1;
  if (Number.isNaN(idx) || idx < 0 || idx > 11) return isoDate;
  return `${MONTH_NAMES[idx]} ${year}`;
}

export function formatTargetValue(value, target) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) {
    return "—";
  }
  const num = Number(value);
  if (target === "eur_usd") {
    return num.toFixed(4);
  }
  return `${num.toFixed(2)}%`;
}

export function formatTargetSignedDelta(value, target) {
  if (value === null || value === undefined || Number.isNaN(Number(value))) {
    return "—";
  }
  const num = Number(value);
  const sign = num >= 0 ? "+" : "";
  if (target === "eur_usd") {
    return `${sign}${num.toFixed(4)}`;
  }
  return `${sign}${num.toFixed(2)} pp`;
}

export function humanizeFeatureName(feature) {
  return FEATURE_LABELS[feature] || feature.replace(/_/g, " ");
}

/**
 * Merge historical observations with SARIMA and XGBoost forecasts.
 * Anchors forecast curves at the last historical point so lines and 95% CI bands connect seamlessly.
 */
export function buildForecastChartData(forecastResponse) {
  if (!forecastResponse) return [];

  const history = forecastResponse.history || [];
  const sarimaList = forecastResponse.sarima?.forecasts || [];
  const xgbList = forecastResponse.xgboost?.forecasts || [];
  const lastHistIdx = history.length - 1;

  const rows = history.map((pt, idx) => {
    const isAnchor = idx === lastHistIdx;
    return {
      date: pt.date,
      label: formatMonthShort(pt.date),
      actual: pt.value,
      sarimaPoint: isAnchor ? pt.value : null,
      sarimaBand: isAnchor ? [pt.value, pt.value] : null,
      sarimaLower: isAnchor ? pt.value : null,
      sarimaUpper: isAnchor ? pt.value : null,
      xgbPoint: isAnchor ? pt.value : null,
      xgbBand: isAnchor ? [pt.value, pt.value] : null,
      xgbLower: isAnchor ? pt.value : null,
      xgbUpper: isAnchor ? pt.value : null,
      isForecast: false,
    };
  });

  const sarimaByDate = new Map(sarimaList.map((f) => [f.date, f]));
  const xgbByDate = new Map(xgbList.map((f) => [f.date, f]));
  const orderedDates = Array.from(
    new Set([...sarimaList.map((f) => f.date), ...xgbList.map((f) => f.date)])
  ).sort();

  for (const dt of orderedDates) {
    const s = sarimaByDate.get(dt);
    const x = xgbByDate.get(dt);
    rows.push({
      date: dt,
      label: formatMonthShort(dt),
      actual: null,
      sarimaPoint: s ? s.point : null,
      sarimaBand: s ? [s.ci_lower, s.ci_upper] : null,
      sarimaLower: s ? s.ci_lower : null,
      sarimaUpper: s ? s.ci_upper : null,
      xgbPoint: x ? x.point : null,
      xgbBand: x ? [x.ci_lower, x.ci_upper] : null,
      xgbLower: x ? x.ci_lower : null,
      xgbUpper: x ? x.ci_upper : null,
      horizon: s?.horizon ?? x?.horizon ?? null,
      isForecast: true,
    });
  }

  return rows;
}
