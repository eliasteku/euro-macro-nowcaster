import { useCallback, useEffect, useState } from "react";
import {
  fetchBacktest,
  fetchForecast,
  fetchSeries,
  refreshMacroData,
} from "./api/client";
import { ComparisonTable } from "./components/ComparisonTable";
import { ControlPanel } from "./components/ControlPanel";
import { ForecastChart } from "./components/ForecastChart";
import { HeaderBar } from "./components/HeaderBar";
import { KpiCards } from "./components/KpiCards";
import { MacroDriversChart } from "./components/MacroDriversChart";
import { MethodologyModal } from "./components/MethodologyModal";
import { applyTheme, getInitialTheme } from "./utils/theme";

export default function App() {
  const [theme, setTheme] = useState(getInitialTheme);
  const [target, setTarget] = useState("hicp_yoy");
  const [horizon, setHorizon] = useState(6);
  const [lookbackMonths, setLookbackMonths] = useState(120);
  const [backtestHorizon, setBacktestHorizon] = useState(1);
  const [sarimaAuto, setSarimaAuto] = useState(true);

  const [showSarima, setShowSarima] = useState(true);
  const [showXgb, setShowXgb] = useState(true);
  const [showConfidence, setShowConfidence] = useState(true);
  const [methodologyOpen, setMethodologyOpen] = useState(false);

  const [seriesData, setSeriesData] = useState(null);
  const [forecastData, setForecastData] = useState(null);
  const [backtestData, setBacktestData] = useState(null);

  const [forecastLoading, setForecastLoading] = useState(true);
  const [backtestLoading, setBacktestLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [errorMsg, setErrorMsg] = useState(null);

  const isDark = theme === "dark";

  useEffect(() => {
    applyTheme(theme);
  }, [theme]);

  const handleToggleTheme = () => {
    setTheme((prev) => (prev === "dark" ? "light" : "dark"));
  };

  const loadSeriesAndForecast = useCallback(async () => {
    setForecastLoading(true);
    setErrorMsg(null);
    try {
      const [seriesRes, forecastRes] = await Promise.all([
        fetchSeries(lookbackMonths),
        fetchForecast({
          target,
          horizon,
          lookbackMonths,
          sarimaAuto,
        }),
      ]);
      setSeriesData(seriesRes);
      setForecastData(forecastRes);
    } catch (err) {
      setErrorMsg(err.message || "Failed to load macroeconomic forecasts.");
    } finally {
      setForecastLoading(false);
    }
  }, [target, horizon, lookbackMonths, sarimaAuto]);

  const loadBacktest = useCallback(async () => {
    setBacktestLoading(true);
    try {
      const btRes = await fetchBacktest({
        target,
        horizon: backtestHorizon,
        windows: 12,
        lookbackMonths: Math.max(lookbackMonths, 72),
        sarimaAuto: false,
      });
      setBacktestData(btRes);
    } catch (err) {
      setErrorMsg((prev) => prev || err.message || "Walk-forward backtest failed.");
    } finally {
      setBacktestLoading(false);
    }
  }, [target, backtestHorizon, lookbackMonths]);

  useEffect(() => {
    loadSeriesAndForecast();
  }, [loadSeriesAndForecast]);

  useEffect(() => {
    loadBacktest();
  }, [loadBacktest]);

  const handleRefresh = async () => {
    setRefreshing(true);
    setErrorMsg(null);
    try {
      await refreshMacroData();
      await Promise.all([loadSeriesAndForecast(), loadBacktest()]);
    } catch (err) {
      setErrorMsg(err.message || "Failed to refresh ECB/FRED series.");
    } finally {
      setRefreshing(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#FAF9F6] text-[#18181B] transition-colors duration-150 dark:bg-[#0F1115] dark:text-[#F3F4F6]">
      <HeaderBar
        dataMode={forecastData?.data_mode || seriesData?.data_mode || "cache"}
        latestDate={seriesData?.latest_snapshot?.date || forecastData?.latest_actual_date}
        refreshing={refreshing}
        onRefresh={handleRefresh}
        onOpenMethodology={() => setMethodologyOpen(true)}
        theme={theme}
        onToggleTheme={handleToggleTheme}
      />

      <main className="mx-auto max-w-7xl space-y-4 px-4 py-5 sm:px-6">
        {errorMsg && (
          <div className="rounded border border-red-700/30 bg-red-50 px-3.5 py-2.5 text-xs text-red-900 dark:border-red-500/40 dark:bg-red-950/30 dark:text-red-200">
            <span className="font-mono font-semibold uppercase tracking-wider">Error:</span>{" "}
            {errorMsg}
          </div>
        )}

        <ControlPanel
          target={target}
          onTargetChange={setTarget}
          horizon={horizon}
          onHorizonChange={setHorizon}
          lookbackMonths={lookbackMonths}
          onLookbackChange={setLookbackMonths}
          backtestHorizon={backtestHorizon}
          onBacktestHorizonChange={setBacktestHorizon}
          showSarima={showSarima}
          onToggleSarima={() => setShowSarima((v) => !v)}
          showXgb={showXgb}
          onToggleXgb={() => setShowXgb((v) => !v)}
          showConfidence={showConfidence}
          onToggleConfidence={() => setShowConfidence((v) => !v)}
          sarimaAuto={sarimaAuto}
          onToggleSarimaAuto={() => setSarimaAuto((v) => !v)}
        />

        <KpiCards
          snapshot={seriesData?.latest_snapshot}
          forecast={forecastData}
          backtest={backtestData}
          target={target}
        />

        <ForecastChart
          forecast={forecastData}
          target={target}
          showSarima={showSarima}
          showXgb={showXgb}
          showConfidence={showConfidence}
          loading={forecastLoading}
          isDark={isDark}
        />

        <MacroDriversChart
          history={forecastData?.history || seriesData?.records}
          featureImportances={forecastData?.xgboost?.feature_importances}
          calibrationSamples={forecastData?.xgboost?.calibration_samples || 0}
          isDark={isDark}
        />

        <ComparisonTable
          forecast={forecastData}
          backtest={backtestData}
          target={target}
          backtestLoading={backtestLoading}
          isDark={isDark}
        />
      </main>

      <MethodologyModal open={methodologyOpen} onClose={() => setMethodologyOpen(false)} />
    </div>
  );
}
