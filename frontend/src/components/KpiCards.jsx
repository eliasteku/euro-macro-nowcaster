import { formatMonthShort, formatTargetValue } from "../utils/formatters";

export function KpiCards({ snapshot, forecast, backtest, target }) {
  const sarimaLast = forecast?.sarima?.forecasts?.[forecast.sarima.forecasts.length - 1];
  const xgbLast = forecast?.xgboost?.forecasts?.[forecast.xgboost.forecasts.length - 1];
  const horizonLabel = forecast?.horizon ? `T+${forecast.horizon}M` : "NOWCAST";
  const winner = backtest?.winner_by_rmse;

  const rateDiffText =
    snapshot?.rate_diff !== null && snapshot?.rate_diff !== undefined
      ? `${snapshot.rate_diff >= 0 ? "+" : ""}${snapshot.rate_diff.toFixed(2)} pp vs Fed`
      : "Fed Funds unavailable";

  return (
    <section className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4">
      <div className="rounded border border-[#E2E0D8] bg-[#FFFFFF] p-3.5 dark:border-[#262A34] dark:bg-[#161920]">
        <div className="flex items-center justify-between font-mono text-[10px] uppercase tracking-[0.08em] text-[#52525B] dark:text-[#9CA3AF]">
          <span>Eurozone HICP (YoY)</span>
          <span>UNIT: % Y/Y</span>
        </div>
        <div className="mt-1.5 font-mono text-2xl font-semibold tracking-tight tabular-nums text-[#18181B] dark:text-[#F3F4F6]">
          {snapshot ? `${snapshot.hicp_yoy.toFixed(2)}%` : "—"}
        </div>
        <div className="mt-1.5 border-t border-[#E2E0D8] pt-1.5 font-mono text-[11px] tabular-nums text-[#52525B] dark:border-[#262A34] dark:text-[#9CA3AF]">
          OBS: {snapshot ? formatMonthShort(snapshot.date) : "—"} &middot; ECB TARGET: 2.00%
        </div>
      </div>

      <div className="rounded border border-[#E2E0D8] bg-[#FFFFFF] p-3.5 dark:border-[#262A34] dark:bg-[#161920]">
        <div className="flex items-center justify-between font-mono text-[10px] uppercase tracking-[0.08em] text-[#52525B] dark:text-[#9CA3AF]">
          <span>ECB Deposit Rate</span>
          <span>UNIT: % P.A.</span>
        </div>
        <div className="mt-1.5 font-mono text-2xl font-semibold tracking-tight tabular-nums text-[#18181B] dark:text-[#F3F4F6]">
          {snapshot ? `${snapshot.ecb_dfr.toFixed(2)}%` : "—"}
        </div>
        <div className="mt-1.5 border-t border-[#E2E0D8] pt-1.5 font-mono text-[11px] tabular-nums text-[#52525B] dark:border-[#262A34] dark:text-[#9CA3AF]">
          SPREAD:{" "}
          <span className="font-medium text-[#18181B] dark:text-[#F3F4F6]">{rateDiffText}</span>
        </div>
      </div>

      <div className="rounded border border-[#E2E0D8] bg-[#FFFFFF] p-3.5 dark:border-[#262A34] dark:bg-[#161920]">
        <div className="flex items-center justify-between font-mono text-[10px] uppercase tracking-[0.08em] text-[#52525B] dark:text-[#9CA3AF]">
          <span>EUR / USD Spot (Avg)</span>
          <span>ECB EXR</span>
        </div>
        <div className="mt-1.5 font-mono text-2xl font-semibold tracking-tight tabular-nums text-[#18181B] dark:text-[#F3F4F6]">
          {snapshot ? snapshot.eur_usd.toFixed(4) : "—"}
        </div>
        <div className="mt-1.5 border-t border-[#E2E0D8] pt-1.5 font-mono text-[11px] text-[#52525B] dark:border-[#262A34] dark:text-[#9CA3AF]">
          USD PER 1 EUR &middot; MONTHLY SERIES
        </div>
      </div>

      <div className="rounded border border-[#E2E0D8] bg-[#FFFFFF] p-3.5 dark:border-[#262A34] dark:bg-[#161920]">
        <div className="flex items-center justify-between font-mono text-[10px] uppercase tracking-[0.08em] text-[#52525B] dark:text-[#9CA3AF]">
          <span>{horizonLabel} Nowcast</span>
          <span>SARIMA vs XGB</span>
        </div>
        <div className="mt-1.5 flex items-baseline gap-3 font-mono tabular-nums">
          <div>
            <span className="mr-1 text-[10px] font-semibold uppercase tracking-wider text-[#1E3A8A] dark:text-blue-400">
              SAR
            </span>
            <span className="text-lg font-semibold text-[#18181B] dark:text-[#F3F4F6]">
              {sarimaLast ? formatTargetValue(sarimaLast.point, target) : "—"}
            </span>
          </div>
          <span className="text-[#E2E0D8] dark:text-[#262A34]">|</span>
          <div>
            <span className="mr-1 text-[10px] font-semibold uppercase tracking-wider text-[#C2410C] dark:text-orange-400">
              XGB
            </span>
            <span className="text-lg font-semibold text-[#18181B] dark:text-[#F3F4F6]">
              {xgbLast ? formatTargetValue(xgbLast.point, target) : "—"}
            </span>
          </div>
        </div>
        <div className="mt-1.5 border-t border-[#E2E0D8] pt-1.5 font-mono text-[11px] text-[#52525B] dark:border-[#262A34] dark:text-[#9CA3AF]">
          RMSE LEADER:{" "}
          <span
            className={`font-semibold uppercase ${
              winner === "xgboost"
                ? "text-[#C2410C] dark:text-orange-400"
                : winner === "sarima"
                  ? "text-[#1E3A8A] dark:text-blue-400"
                  : "text-[#18181B] dark:text-[#F3F4F6]"
            }`}
          >
            {winner || "—"}
          </span>
        </div>
      </div>
    </section>
  );
}
