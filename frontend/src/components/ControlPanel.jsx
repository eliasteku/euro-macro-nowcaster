const LOOKBACK_OPTIONS = [
  { label: "3Y", value: 36 },
  { label: "5Y", value: 60 },
  { label: "10Y", value: 120 },
  { label: "Max", value: 240 },
];

export function ControlPanel({
  target,
  onTargetChange,
  horizon,
  onHorizonChange,
  lookbackMonths,
  onLookbackChange,
  backtestHorizon,
  onBacktestHorizonChange,
  showSarima,
  onToggleSarima,
  showXgb,
  onToggleXgb,
  showConfidence,
  onToggleConfidence,
  sarimaAuto,
  onToggleSarimaAuto,
}) {
  return (
    <section className="rounded border border-[#E2E0D8] bg-[#FFFFFF] px-4 py-3 dark:border-[#262A34] dark:bg-[#161920]">
      <div className="flex flex-col gap-3.5 lg:flex-row lg:items-center lg:justify-between">
        {/* Target Selector */}
        <div className="flex flex-col gap-1">
          <span className="font-mono text-[10px] font-semibold uppercase tracking-[0.08em] text-[#52525B] dark:text-[#9CA3AF]">
            Target Series
          </span>
          <div className="inline-flex rounded border border-[#E2E0D8] bg-[#FAF9F6] p-0.5 dark:border-[#262A34] dark:bg-[#0F1115]">
            <button
              type="button"
              onClick={() => onTargetChange("hicp_yoy")}
              className={`rounded-sm px-2.5 py-1 text-xs font-medium transition-colors ${
                target === "hicp_yoy"
                  ? "border border-[#E2E0D8] bg-[#FFFFFF] text-[#1E3A8A] dark:border-[#353B48] dark:bg-[#1E232D] dark:text-blue-400"
                  : "border border-transparent text-[#52525B] hover:text-[#18181B] dark:text-[#9CA3AF] dark:hover:text-[#F3F4F6]"
              }`}
            >
              Eurozone HICP YoY (%)
            </button>
            <button
              type="button"
              onClick={() => onTargetChange("eur_usd")}
              className={`rounded-sm px-2.5 py-1 text-xs font-medium transition-colors ${
                target === "eur_usd"
                  ? "border border-[#E2E0D8] bg-[#FFFFFF] text-[#1E3A8A] dark:border-[#353B48] dark:bg-[#1E232D] dark:text-blue-400"
                  : "border border-transparent text-[#52525B] hover:text-[#18181B] dark:text-[#9CA3AF] dark:hover:text-[#F3F4F6]"
              }`}
            >
              EUR / USD Spot
            </button>
          </div>
        </div>

        {/* Horizon Slider */}
        <div className="flex min-w-[190px] flex-col gap-1.5">
          <div className="flex items-center justify-between font-mono text-[10px] font-semibold uppercase tracking-[0.08em] text-[#52525B] dark:text-[#9CA3AF]">
            <span>Forecast Horizon</span>
            <span className="tabular-nums text-[#1E3A8A] dark:text-blue-400">
              {horizon} {horizon === 1 ? "Month" : "Months"}
            </span>
          </div>
          <input
            type="range"
            min={1}
            max={12}
            value={horizon}
            onChange={(e) => onHorizonChange(Number(e.target.value))}
            aria-label="Forecast Horizon Months"
            className="h-1.5 w-full cursor-pointer appearance-none rounded-sm bg-[#E2E0D8] accent-[#1E3A8A] dark:bg-[#262A34] dark:accent-[#60A5FA]"
          />
        </div>

        {/* Lookback & Backtest Step */}
        <div className="flex flex-wrap items-center gap-3.5">
          <div className="flex flex-col gap-1">
            <span className="font-mono text-[10px] font-semibold uppercase tracking-[0.08em] text-[#52525B] dark:text-[#9CA3AF]">
              Lookback Window
            </span>
            <div className="inline-flex rounded border border-[#E2E0D8] bg-[#FAF9F6] p-0.5 dark:border-[#262A34] dark:bg-[#0F1115]">
              {LOOKBACK_OPTIONS.map((opt) => (
                <button
                  key={opt.value}
                  type="button"
                  onClick={() => onLookbackChange(opt.value)}
                  className={`rounded-sm px-2.5 py-1 font-mono text-[11px] font-medium tabular-nums transition-colors ${
                    lookbackMonths === opt.value
                      ? "border border-[#E2E0D8] bg-[#FFFFFF] text-[#18181B] dark:border-[#353B48] dark:bg-[#1E232D] dark:text-[#F3F4F6]"
                      : "border border-transparent text-[#52525B] hover:text-[#18181B] dark:text-[#9CA3AF] dark:hover:text-[#F3F4F6]"
                  }`}
                >
                  {opt.label}
                </button>
              ))}
            </div>
          </div>

          <div className="flex flex-col gap-1">
            <span className="font-mono text-[10px] font-semibold uppercase tracking-[0.08em] text-[#52525B] dark:text-[#9CA3AF]">
              Backtest Step
            </span>
            <div className="inline-flex rounded border border-[#E2E0D8] bg-[#FAF9F6] p-0.5 dark:border-[#262A34] dark:bg-[#0F1115]">
              {[1, 3].map((step) => (
                <button
                  key={step}
                  type="button"
                  onClick={() => onBacktestHorizonChange(step)}
                  className={`rounded-sm px-2.5 py-1 font-mono text-[11px] font-medium tabular-nums transition-colors ${
                    backtestHorizon === step
                      ? "border border-[#E2E0D8] bg-[#FFFFFF] text-[#18181B] dark:border-[#353B48] dark:bg-[#1E232D] dark:text-[#F3F4F6]"
                      : "border border-transparent text-[#52525B] hover:text-[#18181B] dark:text-[#9CA3AF] dark:hover:text-[#F3F4F6]"
                  }`}
                >
                  {step}M
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Layer Toggles */}
        <div className="flex flex-wrap items-center gap-3.5 border-t border-[#E2E0D8] pt-2.5 text-xs lg:border-l lg:border-t-0 lg:pl-4 lg:pt-0 dark:border-[#262A34]">
          <label className="inline-flex cursor-pointer items-center gap-1.5 text-[#18181B] dark:text-[#F3F4F6]">
            <input
              type="checkbox"
              checked={showSarima}
              onChange={onToggleSarima}
              className="rounded-sm border-[#D4D1C7] accent-[#1E3A8A] focus:ring-0 dark:border-[#353B48] dark:bg-[#0F1115] dark:accent-[#60A5FA]"
            />
            <span className="h-2 w-2 bg-[#1E3A8A] dark:bg-[#60A5FA]" />
            <span className="font-medium">SARIMA</span>
          </label>
          <label className="inline-flex cursor-pointer items-center gap-1.5 text-[#18181B] dark:text-[#F3F4F6]">
            <input
              type="checkbox"
              checked={showXgb}
              onChange={onToggleXgb}
              className="rounded-sm border-[#D4D1C7] accent-[#C2410C] focus:ring-0 dark:border-[#353B48] dark:bg-[#0F1115] dark:accent-[#FB923C]"
            />
            <span className="h-2 w-2 bg-[#C2410C] dark:bg-[#FB923C]" />
            <span className="font-medium">XGBoost</span>
          </label>
          <label className="inline-flex cursor-pointer items-center gap-1.5 text-[#52525B] dark:text-[#9CA3AF]">
            <input
              type="checkbox"
              checked={showConfidence}
              onChange={onToggleConfidence}
              className="rounded-sm border-[#D4D1C7] accent-[#1E3A8A] focus:ring-0 dark:border-[#353B48] dark:bg-[#0F1115] dark:accent-[#60A5FA]"
            />
            <span>95% CI</span>
          </label>
          <label className="inline-flex cursor-pointer items-center gap-1.5 text-[#52525B] dark:text-[#9CA3AF]">
            <input
              type="checkbox"
              checked={sarimaAuto}
              onChange={onToggleSarimaAuto}
              className="rounded-sm border-[#D4D1C7] accent-[#1E3A8A] focus:ring-0 dark:border-[#353B48] dark:bg-[#0F1115] dark:accent-[#60A5FA]"
            />
            <span>Auto-AIC</span>
          </label>
        </div>
      </div>
    </section>
  );
}
