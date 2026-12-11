import {
  Area,
  CartesianGrid,
  ComposedChart,
  Line,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  buildForecastChartData,
  formatMonthShort,
  formatTargetValue,
} from "../utils/formatters";
import { CHART_TICK_STYLE, getChartTheme } from "../utils/theme";

function CustomTooltip({ active, payload, target }) {
  if (!active || !payload || payload.length === 0) return null;
  const row = payload[0]?.payload;
  if (!row) return null;

  return (
    <div className="rounded border border-[#D4D1C7] bg-[#FFFFFF]/95 p-2.5 text-xs text-[#18181B] shadow-sm dark:border-[#353B48] dark:bg-[#0F1115]/95 dark:text-[#F3F4F6]">
      <div className="mb-1.5 border-b border-[#E2E0D8] pb-1 font-mono text-[11px] font-semibold uppercase tracking-wider dark:border-[#262A34]">
        {row.label}
      </div>
      {row.actual !== null && row.actual !== undefined && (
        <div className="flex items-center justify-between gap-5">
          <span className="text-[#52525B] dark:text-[#9CA3AF]">Actual</span>
          <span className="font-mono font-semibold tabular-nums">
            {formatTargetValue(row.actual, target)}
          </span>
        </div>
      )}
      {row.isForecast && row.sarimaPoint !== null && (
        <div className="mt-1 border-t border-[#E2E0D8] pt-1 dark:border-[#262A34]">
          <div className="flex items-center justify-between gap-5 text-[#1E3A8A] dark:text-blue-400">
            <span className="font-medium">SARIMA</span>
            <span className="font-mono font-semibold tabular-nums">
              {formatTargetValue(row.sarimaPoint, target)}
            </span>
          </div>
          <div className="font-mono text-[10px] tabular-nums text-[#52525B] dark:text-[#9CA3AF]">
            95% CI: [{formatTargetValue(row.sarimaLower, target)},{" "}
            {formatTargetValue(row.sarimaUpper, target)}]
          </div>
        </div>
      )}
      {row.isForecast && row.xgbPoint !== null && (
        <div className="mt-1 border-t border-[#E2E0D8] pt-1 dark:border-[#262A34]">
          <div className="flex items-center justify-between gap-5 text-[#C2410C] dark:text-orange-400">
            <span className="font-medium">XGBoost</span>
            <span className="font-mono font-semibold tabular-nums">
              {formatTargetValue(row.xgbPoint, target)}
            </span>
          </div>
          <div className="font-mono text-[10px] tabular-nums text-[#52525B] dark:text-[#9CA3AF]">
            95% CI: [{formatTargetValue(row.xgbLower, target)},{" "}
            {formatTargetValue(row.xgbUpper, target)}]
          </div>
        </div>
      )}
    </div>
  );
}

export function ForecastChart({
  forecast,
  target,
  showSarima,
  showXgb,
  showConfidence,
  loading,
  isDark = false,
}) {
  const ct = getChartTheme(isDark);
  const tickProps = { ...CHART_TICK_STYLE, fill: ct.tick };
  const chartData = buildForecastChartData(forecast);
  const anchorLabel = forecast?.latest_actual_date
    ? formatMonthShort(forecast.latest_actual_date)
    : null;

  const title =
    target === "eur_usd"
      ? "EUR / USD Spot Rate — Historical & Multi-Horizon Nowcast"
      : "Eurozone HICP Inflation (YoY %) — Historical & Multi-Horizon Nowcast";

  const sarimaOrderText = forecast?.sarima
    ? `SARIMA(${forecast.sarima.order.join(",")})(${forecast.sarima.seasonal_order.join(",")}) · AIC ${forecast.sarima.aic}`
    : "";

  return (
    <section className="rounded border border-[#E2E0D8] bg-[#FFFFFF] p-4 dark:border-[#262A34] dark:bg-[#161920]">
      <div className="mb-3 flex flex-col gap-2 border-b border-[#E2E0D8] pb-3 sm:flex-row sm:items-end sm:justify-between dark:border-[#262A34]">
        <div>
          <div className="font-mono text-[10px] uppercase tracking-[0.08em] text-[#52525B] dark:text-[#9CA3AF]">
            MODEL PROJECTION &middot; CONFIDENCE INTERVAL: 95%
          </div>
          <h2 className="mt-0.5 text-base font-semibold tracking-tight text-[#18181B] dark:text-[#F3F4F6]">
            {title}
          </h2>
          <p className="text-xs text-[#52525B] dark:text-[#9CA3AF]">
            Classical state-space SARIMA benchmark vs. multivariate direct XGBoost
          </p>
        </div>
        {sarimaOrderText && (
          <span className="inline-flex w-fit items-center rounded-sm border border-[#E2E0D8] bg-[#FAF9F6] px-2 py-1 font-mono text-[11px] tabular-nums text-[#1E3A8A] dark:border-[#262A34] dark:bg-[#0F1115] dark:text-blue-400">
            {sarimaOrderText}
          </span>
        )}
      </div>

      <div className="h-[360px] w-full">
        {loading && chartData.length === 0 ? (
          <div className="flex h-full items-center justify-center font-mono text-xs text-[#52525B] dark:text-[#9CA3AF]">
            RUNNING ECONOMETRIC &amp; ML FORECASTS...
          </div>
        ) : (
          <ResponsiveContainer width="100%" height="100%">
            <ComposedChart data={chartData} margin={{ top: 10, right: 16, left: 0, bottom: 8 }}>
              <CartesianGrid stroke={ct.grid} strokeDasharray="2 3" vertical={false} />
              <XAxis
                dataKey="label"
                stroke={ct.axisLine}
                tick={tickProps}
                minTickGap={28}
              />
              <YAxis
                stroke={ct.axisLine}
                tick={tickProps}
                domain={["auto", "auto"]}
                tickFormatter={(val) =>
                  target === "eur_usd" ? Number(val).toFixed(2) : `${Number(val).toFixed(1)}%`
                }
                width={54}
              />
              <Tooltip content={<CustomTooltip target={target} />} />

              {anchorLabel && (
                <ReferenceLine
                  x={anchorLabel}
                  stroke={ct.originLine}
                  strokeDasharray="4 4"
                  label={{
                    value: "Nowcast Origin",
                    position: "insideTopLeft",
                    fill: ct.tick,
                    fontSize: 10,
                    fontFamily: CHART_TICK_STYLE.fontFamily,
                  }}
                />
              )}

              {showSarima && showConfidence && (
                <Area
                  type="monotone"
                  dataKey="sarimaBand"
                  stroke="none"
                  fill={ct.sarima}
                  fillOpacity={ct.sarimaBandOpacity}
                  isAnimationActive={false}
                />
              )}

              {showXgb && showConfidence && (
                <Area
                  type="monotone"
                  dataKey="xgbBand"
                  stroke="none"
                  fill={ct.xgb}
                  fillOpacity={ct.xgbBandOpacity}
                  isAnimationActive={false}
                />
              )}

              <Line
                type="monotone"
                dataKey="actual"
                name="Actual"
                stroke={ct.actual}
                strokeWidth={2}
                dot={false}
                connectNulls={false}
                isAnimationActive={false}
              />

              {showSarima && (
                <Line
                  type="monotone"
                  dataKey="sarimaPoint"
                  name="SARIMA"
                  stroke={ct.sarima}
                  strokeWidth={2.2}
                  strokeDasharray="6 4"
                  dot={{ r: 2.5, fill: ct.sarima }}
                  connectNulls={false}
                  isAnimationActive={false}
                />
              )}

              {showXgb && (
                <Line
                  type="monotone"
                  dataKey="xgbPoint"
                  name="XGBoost"
                  stroke={ct.xgb}
                  strokeWidth={2.2}
                  strokeDasharray="3 3"
                  dot={{ r: 2.5, fill: ct.xgb }}
                  connectNulls={false}
                  isAnimationActive={false}
                />
              )}
            </ComposedChart>
          </ResponsiveContainer>
        )}
      </div>

      <div className="mt-2.5 flex flex-wrap items-center gap-5 border-t border-[#E2E0D8] pt-2.5 text-xs text-[#52525B] dark:border-[#262A34] dark:text-[#9CA3AF]">
        <span className="inline-flex items-center gap-2">
          <span className="h-0.5 w-5 bg-[#18181B] dark:bg-[#F3F4F6]" /> Historical Actual
        </span>
        {showSarima && (
          <span className="inline-flex items-center gap-2">
            <span className="h-0.5 w-5 border-b-2 border-dashed border-[#1E3A8A] dark:border-[#60A5FA]" />
            SARIMA Forecast &amp; 95% CI
          </span>
        )}
        {showXgb && (
          <span className="inline-flex items-center gap-2">
            <span className="h-0.5 w-5 border-b-2 border-dotted border-[#C2410C] dark:border-[#FB923C]" />
            XGBoost Forecast &amp; Conformal 95% CI
          </span>
        )}
      </div>
    </section>
  );
}
