import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { formatMonthShort, humanizeFeatureName } from "../utils/formatters";
import { CHART_TICK_STYLE, getChartTheme } from "../utils/theme";

function DriversTooltip({ active, payload }) {
  if (!active || !payload || payload.length === 0) return null;
  const row = payload[0]?.payload;
  if (!row) return null;

  return (
    <div className="rounded border border-[#D4D1C7] bg-[#FFFFFF]/95 p-2.5 text-xs text-[#18181B] shadow-sm dark:border-[#353B48] dark:bg-[#0F1115]/95 dark:text-[#F3F4F6]">
      <div className="mb-1.5 border-b border-[#E2E0D8] pb-1 font-mono text-[11px] font-semibold uppercase tracking-wider dark:border-[#262A34]">
        {row.label}
      </div>
      <div className="flex justify-between gap-5 text-[#1E3A8A] dark:text-blue-400">
        <span>ECB Deposit Rate</span>
        <span className="font-mono font-semibold tabular-nums">{row.ecb_dfr?.toFixed(2)}%</span>
      </div>
      {row.fed_funds !== null && row.fed_funds !== undefined && (
        <div className="flex justify-between gap-5 text-[#C2410C] dark:text-orange-400">
          <span>Fed Funds Rate</span>
          <span className="font-mono font-semibold tabular-nums">{row.fed_funds.toFixed(2)}%</span>
        </div>
      )}
      {row.rate_diff !== null && row.rate_diff !== undefined && (
        <div className="flex justify-between gap-5 text-[#0F766E] dark:text-teal-400">
          <span>ECB–Fed Spread</span>
          <span className="font-mono font-semibold tabular-nums">
            {row.rate_diff >= 0 ? "+" : ""}
            {row.rate_diff.toFixed(2)} pp
          </span>
        </div>
      )}
    </div>
  );
}

export function MacroDriversChart({
  history,
  featureImportances,
  calibrationSamples,
  isDark = false,
}) {
  const ct = getChartTheme(isDark);
  const tickProps = { ...CHART_TICK_STYLE, fill: ct.tick };

  const driverData = (history || []).map((pt) => ({
    ...pt,
    label: formatMonthShort(pt.date),
  }));

  const features = featureImportances || [];
  const maxImportance =
    features.length > 0 ? Math.max(...features.map((f) => f.importance), 0.01) : 1;

  return (
    <section className="grid grid-cols-1 gap-4 lg:grid-cols-12">
      {/* Monetary Policy & Interest Rate Differential */}
      <div className="rounded border border-[#E2E0D8] bg-[#FFFFFF] p-4 dark:border-[#262A34] dark:bg-[#161920] lg:col-span-7">
        <div className="mb-3 border-b border-[#E2E0D8] pb-2.5 dark:border-[#262A34]">
          <div className="font-mono text-[10px] uppercase tracking-[0.08em] text-[#52525B] dark:text-[#9CA3AF]">
            TRANSMISSION CHANNEL &middot; POLICY RATES
          </div>
          <h3 className="mt-0.5 text-sm font-semibold text-[#18181B] dark:text-[#F3F4F6]">
            Monetary Policy &amp; Rate Differential Drivers
          </h3>
          <p className="text-xs text-[#52525B] dark:text-[#9CA3AF]">
            ECB Deposit Facility Rate, US Effective Fed Funds, and ECB–Fed spread (pp)
          </p>
        </div>

        <div className="h-[250px] w-full">
          <ResponsiveContainer width="100%" height="100%">
            <LineChart data={driverData} margin={{ top: 8, right: 12, left: 0, bottom: 4 }}>
              <CartesianGrid stroke={ct.grid} strokeDasharray="2 3" vertical={false} />
              <XAxis
                dataKey="label"
                stroke={ct.axisLine}
                tick={tickProps}
                minTickGap={30}
              />
              <YAxis
                stroke={ct.axisLine}
                tick={tickProps}
                tickFormatter={(v) => `${Number(v).toFixed(1)}%`}
                width={48}
              />
              <Tooltip content={<DriversTooltip />} />
              <Line
                type="stepAfter"
                dataKey="ecb_dfr"
                stroke={ct.ecbRate}
                strokeWidth={2}
                dot={false}
                isAnimationActive={false}
              />
              <Line
                type="monotone"
                dataKey="fed_funds"
                stroke={ct.fedRate}
                strokeWidth={1.8}
                dot={false}
                isAnimationActive={false}
              />
              <Line
                type="monotone"
                dataKey="rate_diff"
                stroke={ct.rateSpread}
                strokeWidth={1.5}
                strokeDasharray="4 3"
                dot={false}
                isAnimationActive={false}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>

        <div className="mt-2.5 flex flex-wrap gap-4 border-t border-[#E2E0D8] pt-2.5 text-xs text-[#52525B] dark:border-[#262A34] dark:text-[#9CA3AF]">
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2 w-2 bg-[#1E3A8A] dark:bg-[#60A5FA]" /> ECB Deposit Rate
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2 w-2 bg-[#C2410C] dark:bg-[#FB923C]" /> US Fed Funds
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2 w-2 bg-[#0F766E] dark:bg-[#2DD4BF]" /> ECB–Fed Spread
          </span>
        </div>
      </div>

      {/* XGBoost Feature Importances */}
      <div className="rounded border border-[#E2E0D8] bg-[#FFFFFF] p-4 dark:border-[#262A34] dark:bg-[#161920] lg:col-span-5">
        <div className="mb-3 flex items-start justify-between gap-2 border-b border-[#E2E0D8] pb-2.5 dark:border-[#262A34]">
          <div>
            <div className="font-mono text-[10px] uppercase tracking-[0.08em] text-[#52525B] dark:text-[#9CA3AF]">
              FEATURE ATTRIBUTION &middot; GAIN SHARE
            </div>
            <h3 className="mt-0.5 text-sm font-semibold text-[#18181B] dark:text-[#F3F4F6]">
              XGBoost Feature Importances
            </h3>
            <p className="text-xs text-[#52525B] dark:text-[#9CA3AF]">
              Top economic &amp; lag drivers averaged across horizons
            </p>
          </div>
          {calibrationSamples > 0 && (
            <span className="rounded-sm border border-[#E2E0D8] bg-[#FAF9F6] px-2 py-0.5 font-mono text-[10px] tabular-nums text-[#52525B] dark:border-[#262A34] dark:bg-[#0F1115] dark:text-[#9CA3AF]">
              {calibrationSamples} OOF PTS
            </span>
          )}
        </div>

        <div className="space-y-2.5">
          {features.slice(0, 8).map((item) => {
            const pctWidth = Math.max(4, Math.round((item.importance / maxImportance) * 100));
            return (
              <div key={item.feature} className="space-y-1">
                <div className="flex items-center justify-between text-xs">
                  <span className="truncate text-[#18181B] dark:text-[#F3F4F6]">
                    {humanizeFeatureName(item.feature)}
                  </span>
                  <span className="ml-2 font-mono text-[11px] font-medium tabular-nums text-[#C2410C] dark:text-orange-400">
                    {(item.importance * 100).toFixed(1)}%
                  </span>
                </div>
                <div className="h-1.5 w-full overflow-hidden bg-[#F0EEE8] dark:bg-[#262A34]">
                  <div
                    className="h-full bg-[#C2410C] dark:bg-[#FB923C]"
                    style={{ width: `${pctWidth}%` }}
                  />
                </div>
              </div>
            );
          })}
          {features.length === 0 && (
            <p className="py-10 text-center font-mono text-xs text-[#52525B] dark:text-[#9CA3AF]">
              NO FEATURE IMPORTANCES LOADED
            </p>
          )}
        </div>
      </div>
    </section>
  );
}
