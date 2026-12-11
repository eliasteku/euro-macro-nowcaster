import { X } from "lucide-react";

export function MethodologyModal({ open, onClose }) {
  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-[#18181B]/50 p-4 backdrop-blur-[2px] dark:bg-[#0F1115]/80"
      role="dialog"
      aria-modal="true"
      aria-label="Economic Methodology"
    >
      <div className="max-h-[88vh] w-full max-w-2xl overflow-y-auto rounded border border-[#E2E0D8] bg-[#FFFFFF] p-5 text-[#18181B] shadow-lg dark:border-[#262A34] dark:bg-[#161920] dark:text-[#F3F4F6]">
        <div className="flex items-start justify-between border-b border-[#E2E0D8] pb-3 dark:border-[#262A34]">
          <div>
            <div className="font-mono text-[10px] uppercase tracking-[0.08em] text-[#52525B] dark:text-[#9CA3AF]">
              TECHNICAL NOTE &middot; ECONOMETRIC SPECIFICATION
            </div>
            <h2 className="mt-0.5 font-serif text-lg font-bold text-[#18181B] dark:text-[#F3F4F6]">
              Economic &amp; Econometric Methodology
            </h2>
            <p className="text-xs text-[#52525B] dark:text-[#9CA3AF]">
              How ECB/FRED macro series power the SARIMA vs. XGBoost nowcaster
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded border border-transparent p-1.5 text-[#52525B] transition-colors hover:border-[#E2E0D8] hover:bg-[#FAF9F6] hover:text-[#18181B] dark:text-[#9CA3AF] dark:hover:border-[#262A34] dark:hover:bg-[#0F1115] dark:hover:text-[#F3F4F6]"
            aria-label="Close methodology modal"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="mt-4 space-y-4 text-xs leading-relaxed text-[#52525B] dark:text-[#9CA3AF]">
          <div>
            <h3 className="font-mono text-[11px] font-semibold uppercase tracking-[0.06em] text-[#1E3A8A] dark:text-blue-400">
              1. Public Data Sources (No API Keys)
            </h3>
            <p className="mt-1.5">
              All series are pulled directly from the ECB Data Portal SDMX CSV API and FRED{" "}
              <code className="rounded-sm border border-[#E2E0D8] bg-[#FAF9F6] px-1 py-0.5 font-mono text-[11px] text-[#18181B] dark:border-[#262A34] dark:bg-[#0F1115] dark:text-[#F3F4F6]">
                fredgraph.csv
              </code>{" "}
              endpoints, aligned on a canonical month-start grid: Eurozone HICP All-Items Index &amp;
              YoY % (
              <code className="rounded-sm border border-[#E2E0D8] bg-[#FAF9F6] px-1 py-0.5 font-mono text-[11px] text-[#18181B] dark:border-[#262A34] dark:bg-[#0F1115] dark:text-[#F3F4F6]">
                ICP/M.U2.N.000000.4.INX
              </code>{" "}
              /{" "}
              <code className="rounded-sm border border-[#E2E0D8] bg-[#FAF9F6] px-1 py-0.5 font-mono text-[11px] text-[#18181B] dark:border-[#262A34] dark:bg-[#0F1115] dark:text-[#F3F4F6]">
                CP0000EZ19M086NEST
              </code>
              ), ECB Deposit Facility Rate (
              <code className="rounded-sm border border-[#E2E0D8] bg-[#FAF9F6] px-1 py-0.5 font-mono text-[11px] text-[#18181B] dark:border-[#262A34] dark:bg-[#0F1115] dark:text-[#F3F4F6]">
                ECBDFR
              </code>
              ), EUR/USD spot (
              <code className="rounded-sm border border-[#E2E0D8] bg-[#FAF9F6] px-1 py-0.5 font-mono text-[11px] text-[#18181B] dark:border-[#262A34] dark:bg-[#0F1115] dark:text-[#F3F4F6]">
                EXR/M.USD.EUR.SP00.A
              </code>{" "}
              /{" "}
              <code className="rounded-sm border border-[#E2E0D8] bg-[#FAF9F6] px-1 py-0.5 font-mono text-[11px] text-[#18181B] dark:border-[#262A34] dark:bg-[#0F1115] dark:text-[#F3F4F6]">
                DEXUSEU
              </code>
              ), and US Effective Fed Funds (
              <code className="rounded-sm border border-[#E2E0D8] bg-[#FAF9F6] px-1 py-0.5 font-mono text-[11px] text-[#18181B] dark:border-[#262A34] dark:bg-[#0F1115] dark:text-[#F3F4F6]">
                FEDFUNDS
              </code>
              ).
            </p>
          </div>

          <div className="border-t border-[#E2E0D8] pt-3 dark:border-[#262A34]">
            <h3 className="font-mono text-[11px] font-semibold uppercase tracking-[0.06em] text-[#1E3A8A] dark:text-blue-400">
              2. Macroeconomic Transmission Channels
            </h3>
            <ul className="mt-1.5 list-disc space-y-1.5 pl-4">
              <li>
                <strong className="text-[#18181B] dark:text-[#F3F4F6]">
                  Eurozone HICP Inflation:
                </strong>{" "}
                Captures inflation persistence (1–12m lags &amp; seasonal Fourier terms), monetary
                policy tightening lags (3–12m lagged ECB Deposit Rate), and exchange-rate
                pass-through via EUR/USD YoY shifts.
              </li>
              <li>
                <strong className="text-[#18181B] dark:text-[#F3F4F6]">
                  EUR / USD Exchange Rate:
                </strong>{" "}
                Grounded in Uncovered Interest Parity (UIP) using the ECB–Fed policy rate
                differential (
                <code className="rounded-sm border border-[#E2E0D8] bg-[#FAF9F6] px-1 py-0.5 font-mono text-[11px] text-[#18181B] dark:border-[#262A34] dark:bg-[#0F1115] dark:text-[#F3F4F6]">
                  ECBDFR - FEDFUNDS
                </code>
                ), rate-spread momentum, and inflation differentials.
              </li>
            </ul>
          </div>

          <div className="border-t border-[#E2E0D8] pt-3 dark:border-[#262A34]">
            <h3 className="font-mono text-[11px] font-semibold uppercase tracking-[0.06em] text-[#1E3A8A] dark:text-blue-400">
              3. SARIMA vs. Direct Multi-Horizon XGBoost
            </h3>
            <ul className="mt-1.5 list-disc space-y-1.5 pl-4">
              <li>
                <strong className="text-[#18181B] dark:text-[#F3F4F6]">
                  SARIMA (statsmodels):
                </strong>{" "}
                Univariate seasonal state-space benchmark selected via AIC with analytical Gaussian
                95% confidence bands.
              </li>
              <li>
                <strong className="text-[#18181B] dark:text-[#F3F4F6]">
                  XGBoost (Direct Multi-Horizon):
                </strong>{" "}
                Trains one regularized tree ensemble per horizon <em>h</em> using strictly
                backward-looking macro features (zero look-ahead). For EUR/USD, it predicts
                multi-month level changes <em>&Delta;h</em> so trees extrapolate smoothly.
                Uncertainty is quantified via finite-sample conformalized 95% intervals calibrated on
                expanding time-series residuals.
              </li>
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
}
