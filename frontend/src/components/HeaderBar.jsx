import { Moon, RefreshCw, Sun } from "lucide-react";
import { formatMonthShort } from "../utils/formatters";

const MODE_TAG = {
  live: {
    label: "STATUS: LIVE",
    classes:
      "border-emerald-800/25 bg-emerald-50 text-emerald-900 dark:border-emerald-500/30 dark:bg-emerald-950/40 dark:text-emerald-300",
  },
  cache: {
    label: "STATUS: CACHED",
    classes:
      "border-[#1E3A8A]/25 bg-[#1E3A8A]/5 text-[#1E3A8A] dark:border-blue-400/30 dark:bg-blue-950/40 dark:text-blue-300",
  },
  fallback: {
    label: "STATUS: OFFLINE SNAPSHOT",
    classes:
      "border-[#C2410C]/30 bg-orange-50 text-[#C2410C] dark:border-orange-400/30 dark:bg-orange-950/40 dark:text-orange-300",
  },
};

export function HeaderBar({
  dataMode,
  latestDate,
  refreshing,
  onRefresh,
  onOpenMethodology,
  theme,
  onToggleTheme,
}) {
  const modeTag = MODE_TAG[dataMode] || MODE_TAG.cache;
  const isDark = theme === "dark";

  return (
    <header className="border-b border-[#E2E0D8] border-t-2 border-t-[#1E3A8A] bg-[#FFFFFF] dark:border-[#262A34] dark:border-t-[#60A5FA] dark:bg-[#161920]">
      <div className="mx-auto flex max-w-7xl flex-col gap-3 px-4 py-3.5 sm:flex-row sm:items-end sm:justify-between sm:px-6">
        <div>
          <div className="flex flex-wrap items-center gap-2 font-mono text-[10px] uppercase tracking-[0.08em] text-[#52525B] dark:text-[#9CA3AF]">
            <span>SOURCE: ECB SDMX / FRED</span>
            <span aria-hidden="true">&middot;</span>
            <span>FREQ: MONTHLY</span>
            <span aria-hidden="true">&middot;</span>
            <span>
              RELEASE:{" "}
              <strong className="font-semibold tabular-nums text-[#18181B] dark:text-[#F3F4F6]">
                {latestDate ? formatMonthShort(latestDate) : "LOADING"}
              </strong>
            </span>
          </div>

          <div className="mt-1 flex flex-wrap items-center gap-2.5">
            <h1 className="font-serif text-xl font-bold tracking-tight text-[#18181B] dark:text-[#F3F4F6] sm:text-[22px]">
              Eurozone Inflation &amp; EUR/USD Nowcaster
            </h1>
            <span
              className={`inline-flex items-center rounded-sm border px-1.5 py-0.5 font-mono text-[10px] font-medium tracking-[0.06em] ${modeTag.classes}`}
            >
              {modeTag.label}
            </span>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={onToggleTheme}
            aria-label={isDark ? "Switch to light mode" : "Switch to dark mode"}
            title={isDark ? "Switch to light mode" : "Switch to dark mode"}
            className="inline-flex items-center gap-1.5 rounded border border-[#E2E0D8] bg-[#FAF9F6] px-2.5 py-1.5 text-xs font-medium text-[#18181B] transition-colors hover:bg-[#F0EEE8] dark:border-[#262A34] dark:bg-[#0F1115] dark:text-[#F3F4F6] dark:hover:bg-[#1E232D]"
          >
            {isDark ? <Sun className="h-3.5 w-3.5 text-amber-400" /> : <Moon className="h-3.5 w-3.5 text-[#1E3A8A]" />}
            <span>{isDark ? "Light" : "Dark"}</span>
          </button>

          <button
            type="button"
            onClick={onOpenMethodology}
            className="inline-flex items-center rounded border border-[#E2E0D8] bg-[#FFFFFF] px-3 py-1.5 text-xs font-medium text-[#18181B] transition-colors hover:bg-[#FAF9F6] dark:border-[#262A34] dark:bg-[#161920] dark:text-[#F3F4F6] dark:hover:bg-[#1E232D]"
          >
            Methodology
          </button>

          <button
            type="button"
            onClick={onRefresh}
            disabled={refreshing}
            className="inline-flex items-center gap-1.5 rounded border border-[#1E3A8A] bg-[#1E3A8A] px-3 py-1.5 text-xs font-medium text-white transition-colors hover:bg-[#172E6E] disabled:cursor-not-allowed disabled:opacity-50 dark:border-blue-500/60 dark:bg-[#1E3A8A] dark:text-[#F3F4F6] dark:hover:bg-blue-800"
          >
            <RefreshCw className={`h-3 w-3 ${refreshing ? "animate-spin" : ""}`} />
            {refreshing ? "Refreshing..." : "Refresh Data"}
          </button>
        </div>
      </div>
    </header>
  );
}
