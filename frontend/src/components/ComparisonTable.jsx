import { useState } from "react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import {
  formatMonthShort,
  formatTargetSignedDelta,
  formatTargetValue,
} from "../utils/formatters";
import { CHART_TICK_STYLE, getChartTheme } from "../utils/theme";

function BacktestMetricsCard({ name, metrics, isWinner, accentClass, winnerBorderClass, target }) {
  if (!metrics) return null;

  return (
    <div
      className={`rounded border p-3.5 ${
        isWinner
          ? `border-[#E2E0D8] border-l-2 bg-[#FAF9F6] dark:border-[#262A34] dark:bg-[#0F1115] ${winnerBorderClass}`
          : "border-[#E2E0D8] bg-[#FAF9F6]/60 dark:border-[#262A34] dark:bg-[#0F1115]/60"
      }`}
    >
      <div className="mb-2.5 flex items-center justify-between border-b border-[#E2E0D8] pb-2 dark:border-[#262A34]">
        <span className={`text-xs font-semibold uppercase tracking-wide ${accentClass}`}>
          {name}
        </span>
        {isWinner && (
          <span className="rounded-sm border border-[#1E3A8A]/25 bg-[#1E3A8A]/5 px-1.5 py-0.5 font-mono text-[10px] font-semibold uppercase tracking-[0.06em] text-[#1E3A8A] dark:border-blue-400/30 dark:bg-blue-950/40 dark:text-blue-300">
            LOWEST RMSE
          </span>
        )}
      </div>

      <dl className="grid grid-cols-2 gap-3 text-xs sm:grid-cols-5">
        <div>
          <dt className="font-mono text-[10px] uppercase tracking-wider text-[#52525B] dark:text-[#9CA3AF]">
            RMSE
          </dt>
          <dd className="mt-0.5 font-mono text-sm font-semibold tabular-nums text-[#18181B] dark:text-[#F3F4F6]">
            {target === "eur_usd" ? metrics.rmse.toFixed(4) : metrics.rmse.toFixed(3)}
          </dd>
        </div>
        <div>
          <dt className="font-mono text-[10px] uppercase tracking-wider text-[#52525B] dark:text-[#9CA3AF]">
            MAE
          </dt>
          <dd className="mt-0.5 font-mono text-sm font-semibold tabular-nums text-[#18181B] dark:text-[#F3F4F6]">
            {target === "eur_usd" ? metrics.mae.toFixed(4) : metrics.mae.toFixed(3)}
          </dd>
        </div>
        <div>
          <dt className="font-mono text-[10px] uppercase tracking-wider text-[#52525B] dark:text-[#9CA3AF]">
            MAPE
          </dt>
          <dd className="mt-0.5 font-mono text-sm font-semibold tabular-nums text-[#18181B] dark:text-[#F3F4F6]">
            {metrics.mape.toFixed(2)}%
          </dd>
        </div>
        <div>
          <dt className="font-mono text-[10px] uppercase tracking-wider text-[#52525B] dark:text-[#9CA3AF]">
            Dir. Acc
          </dt>
          <dd className="mt-0.5 font-mono text-sm font-semibold tabular-nums text-[#18181B] dark:text-[#F3F4F6]">
            {metrics.directional_accuracy.toFixed(1)}%
          </dd>
        </div>
        <div>
          <dt className="font-mono text-[10px] uppercase tracking-wider text-[#52525B] dark:text-[#9CA3AF]">
            95% CI Cov
          </dt>
          <dd className="mt-0.5 font-mono text-sm font-semibold tabular-nums text-[#18181B] dark:text-[#F3F4F6]">
            {metrics.ci95_coverage.toFixed(1)}%
          </dd>
        </div>
      </dl>
    </div>
  );
}

function TraceTooltip({ active, payload, target }) {
  if (!active || !payload || payload.length === 0) return null;
  const row = payload[0]?.payload;
  if (!row) return null;

  return (
    <div className="rounded border border-[#D4D1C7] bg-[#FFFFFF]/95 p-2.5 text-xs text-[#18181B] shadow-sm dark:border-[#353B48] dark:bg-[#0F1115]/95 dark:text-[#F3F4F6]">
      <div className="mb-1 border-b border-[#E2E0D8] pb-1 font-mono text-[11px] font-semibold uppercase tracking-wider dark:border-[#262A34]">
        {row.label}
      </div>
      <div className="flex justify-between gap-5">
        <span className="text-[#52525B] dark:text-[#9CA3AF]">Realized</span>
        <span className="font-mono font-semibold tabular-nums">
          {formatTargetValue(row.actual, target)}
        </span>
      </div>
      <div className="flex justify-between gap-5 text-[#1E3A8A] dark:text-blue-400">
        <span>SARIMA</span>
        <span className="font-mono font-semibold tabular-nums">
          {formatTargetValue(row.sarima_pred, target)}
        </span>
      </div>
      <div className="flex justify-between gap-5 text-[#C2410C] dark:text-orange-400">
        <span>XGBoost</span>
        <span className="font-mono font-semibold tabular-nums">
          {formatTargetValue(row.xgb_pred, target)}
        </span>
      </div>
    </div>
  );
}

export function ComparisonTable({
  forecast,
  backtest,
  target,
  backtestLoading,
  isDark = false,
}) {
  const [activeTab, setActiveTab] = useState("forecasts");
  const ct = getChartTheme(isDark);
  const tickProps = { ...CHART_TICK_STYLE, fill: ct.tick };

  const sarimaList = forecast?.sarima?.forecasts || [];
  const xgbList = forecast?.xgboost?.forecasts || [];
  const combinedRows = sarimaList.map((s, idx) => {
    const x = xgbList[idx];
    return {
      date: s.date,
      horizon: s.horizon,
      sarima: s,
      xgb: x,
      spread: x ? x.point - s.point : null,
    };
  });

  const traceData = (backtest?.trace || []).map((pt) => ({
    ...pt,
    label: formatMonthShort(pt.target_date),
  }));

  return (
    <section className="rounded border border-[#E2E0D8] bg-[#FFFFFF] p-4 dark:border-[#262A34] dark:bg-[#161920]">
      <div className="mb-3 flex flex-col gap-3 border-b border-[#E2E0D8] pb-3 sm:flex-row sm:items-end sm:justify-between dark:border-[#262A34]">
        <div>
          <div className="font-mono text-[10px] uppercase tracking-[0.08em] text-[#52525B] dark:text-[#9CA3AF]">
            VERIFICATION &amp; DIAGNOSTICS &middot; OUT-OF-SAMPLE
          </div>
          <h3 className="mt-0.5 text-sm font-semibold text-[#18181B] dark:text-[#F3F4F6]">
            Model Comparison &amp; Walk-Forward Backtest
          </h3>
          <p className="text-xs text-[#52525B] dark:text-[#9CA3AF]">
            Horizon-by-horizon 95% confidence intervals and expanding-window evaluation
          </p>
        </div>

        <div className="inline-flex w-fit rounded border border-[#E2E0D8] bg-[#FAF9F6] p-0.5 dark:border-[#262A34] dark:bg-[#0F1115]">
          <button
            type="button"
            onClick={() => setActiveTab("forecasts")}
            className={`rounded-sm px-3 py-1 text-xs font-medium tabular-nums transition-colors ${
              activeTab === "forecasts"
                ? "border border-[#E2E0D8] bg-[#FFFFFF] text-[#18181B] dark:border-[#353B48] dark:bg-[#1E232D] dark:text-[#F3F4F6]"
                : "border border-transparent text-[#52525B] hover:text-[#18181B] dark:text-[#9CA3AF] dark:hover:text-[#F3F4F6]"
            }`}
          >
            Horizon Forecasts ({combinedRows.length})
          </button>
          <button
            type="button"
            onClick={() => setActiveTab("backtest")}
            className={`rounded-sm px-3 py-1 text-xs font-medium transition-colors ${
              activeTab === "backtest"
                ? "border border-[#E2E0D8] bg-[#FFFFFF] text-[#18181B] dark:border-[#353B48] dark:bg-[#1E232D] dark:text-[#F3F4F6]"
                : "border border-transparent text-[#52525B] hover:text-[#18181B] dark:text-[#9CA3AF] dark:hover:text-[#F3F4F6]"
            }`}
          >
            Walk-Forward Accuracy
          </button>
        </div>
      </div>

      {activeTab === "forecasts" ? (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b-2 border-[#E2E0D8] font-mono text-[10px] uppercase tracking-[0.07em] text-[#52525B] dark:border-[#353B48] dark:text-[#9CA3AF]">
                <th className="py-2 pr-4">Target Month</th>
                <th className="py-2 pr-4">Step</th>
                <th className="py-2 pr-4 text-right text-[#1E3A8A] dark:text-blue-400">
                  SARIMA Point
                </th>
                <th className="py-2 pr-4 text-right text-[#1E3A8A]/80 dark:text-blue-400/80">
                  SARIMA 95% CI
                </th>
                <th className="py-2 pr-4 text-right text-[#C2410C] dark:text-orange-400">
                  XGBoost Point
                </th>
                <th className="py-2 pr-4 text-right text-[#C2410C]/80 dark:text-orange-400/80">
                  XGBoost 95% CI
                </th>
                <th className="py-2 text-right">Spread (XGB - SAR)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E2E0D8] font-mono tabular-nums dark:divide-[#262A34]">
              {combinedRows.map((row) => (
                <tr
                  key={row.date}
                  className="transition-colors hover:bg-[#FAF9F6] dark:hover:bg-[#1B1F28]"
                >
                  <td className="py-2 pr-4 font-sans font-medium text-[#18181B] dark:text-[#F3F4F6]">
                    {formatMonthShort(row.date)}
                  </td>
                  <td className="py-2 pr-4 text-[#52525B] dark:text-[#9CA3AF]">
                    t+{row.horizon}m
                  </td>
                  <td className="py-2 pr-4 text-right font-semibold text-[#1E3A8A] dark:text-blue-400">
                    {formatTargetValue(row.sarima.point, target)}
                  </td>
                  <td className="py-2 pr-4 text-right text-[#52525B] dark:text-[#9CA3AF]">
                    [{formatTargetValue(row.sarima.ci_lower, target)},{" "}
                    {formatTargetValue(row.sarima.ci_upper, target)}]
                  </td>
                  <td className="py-2 pr-4 text-right font-semibold text-[#C2410C] dark:text-orange-400">
                    {row.xgb ? formatTargetValue(row.xgb.point, target) : "—"}
                  </td>
                  <td className="py-2 pr-4 text-right text-[#52525B] dark:text-[#9CA3AF]">
                    {row.xgb
                      ? `[${formatTargetValue(row.xgb.ci_lower, target)}, ${formatTargetValue(row.xgb.ci_upper, target)}]`
                      : "—"}
                  </td>
                  <td className="py-2 text-right text-[#18181B] dark:text-[#F3F4F6]">
                    {row.spread !== null ? formatTargetSignedDelta(row.spread, target) : "—"}
                  </td>
                </tr>
              ))}
              {combinedRows.length === 0 && (
                <tr>
                  <td
                    colSpan={7}
                    className="py-8 text-center font-mono text-xs text-[#52525B] dark:text-[#9CA3AF]"
                  >
                    NO FORECAST ROWS AVAILABLE
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      ) : (
        <div className="space-y-4">
          {backtestLoading && !backtest ? (
            <div className="py-10 text-center font-mono text-xs text-[#52525B] dark:text-[#9CA3AF]">
              RUNNING EXPANDING-WINDOW WALK-FORWARD EVALUATION...
            </div>
          ) : (
            <>
              <div className="grid grid-cols-1 gap-3 lg:grid-cols-2">
                <BacktestMetricsCard
                  name="SARIMA (Univariate Baseline)"
                  metrics={backtest?.sarima_metrics}
                  isWinner={backtest?.winner_by_rmse === "sarima"}
                  accentClass="text-[#1E3A8A] dark:text-blue-400"
                  winnerBorderClass="border-l-[#1E3A8A] dark:border-l-[#60A5FA]"
                  target={target}
                />
                <BacktestMetricsCard
                  name="XGBoost (Multivariate Direct)"
                  metrics={backtest?.xgb_metrics}
                  isWinner={backtest?.winner_by_rmse === "xgboost"}
                  accentClass="text-[#C2410C] dark:text-orange-400"
                  winnerBorderClass="border-l-[#C2410C] dark:border-l-[#FB923C]"
                  target={target}
                />
              </div>

              {traceData.length > 0 && (
                <div className="rounded border border-[#E2E0D8] bg-[#FAF9F6]/60 p-3 dark:border-[#262A34] dark:bg-[#0F1115]/60">
                  <div className="mb-2 flex items-center justify-between font-mono text-[10px] uppercase tracking-[0.06em] text-[#52525B] dark:text-[#9CA3AF]">
                    <span>
                      Out-of-Sample Walk-Forward Trace ({backtest.windows_evaluated} monthly origins,{" "}
                      {backtest.horizon}M step)
                    </span>
                  </div>
                  <div className="h-[210px] w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <LineChart data={traceData} margin={{ top: 6, right: 12, left: 0, bottom: 4 }}>
                        <CartesianGrid stroke={ct.grid} strokeDasharray="2 3" vertical={false} />
                        <XAxis
                          dataKey="label"
                          stroke={ct.axisLine}
                          tick={tickProps}
                        />
                        <YAxis
                          stroke={ct.axisLine}
                          tick={tickProps}
                          domain={["auto", "auto"]}
                          width={50}
                        />
                        <Tooltip content={<TraceTooltip target={target} />} />
                        <Line
                          type="monotone"
                          dataKey="actual"
                          name="Realized"
                          stroke={ct.actual}
                          strokeWidth={2}
                          dot={{ r: 2.2, fill: ct.actual }}
                          isAnimationActive={false}
                        />
                        <Line
                          type="monotone"
                          dataKey="sarima_pred"
                          name="SARIMA"
                          stroke={ct.sarima}
                          strokeWidth={1.8}
                          strokeDasharray="4 3"
                          dot={false}
                          isAnimationActive={false}
                        />
                        <Line
                          type="monotone"
                          dataKey="xgb_pred"
                          name="XGBoost"
                          stroke={ct.xgb}
                          strokeWidth={1.8}
                          strokeDasharray="3 3"
                          dot={false}
                          isAnimationActive={false}
                        />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                </div>
              )}
            </>
          )}
        </div>
      )}
    </section>
  );
}
