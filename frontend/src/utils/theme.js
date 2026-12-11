export const THEME_STORAGE_KEY = "theme";

/**
 * Resolve the initial theme from persisted storage or system preference.
 */
export function resolveInitialTheme({ savedTheme, prefersDark } = {}) {
  if (savedTheme === "dark" || savedTheme === "light") {
    return savedTheme;
  }
  return prefersDark ? "dark" : "light";
}

/**
 * Read the initial theme safely in browser environments.
 */
export function getInitialTheme() {
  if (typeof window === "undefined") return "light";
  try {
    const savedTheme = window.localStorage.getItem(THEME_STORAGE_KEY);
    const prefersDark =
      typeof window.matchMedia === "function" &&
      window.matchMedia("(prefers-color-scheme: dark)").matches;
    return resolveInitialTheme({ savedTheme, prefersDark });
  } catch {
    return "light";
  }
}

/**
 * Persist and apply the active theme class on <html>.
 */
export function applyTheme(theme) {
  if (typeof document !== "undefined") {
    document.documentElement.classList.toggle("dark", theme === "dark");
  }
  if (typeof window !== "undefined") {
    try {
      window.localStorage.setItem(THEME_STORAGE_KEY, theme);
    } catch {
      // Ignore storage errors in restricted environments
    }
  }
}

/**
 * Shared institutional chart color palette for Recharts components.
 */
export function getChartTheme(isDark) {
  if (isDark) {
    return {
      grid: "#262A34",
      axisLine: "#353B48",
      tick: "#9CA3AF",
      originLine: "#6B7280",
      actual: "#F3F4F6",
      sarima: "#60A5FA",
      sarimaBandOpacity: 0.16,
      xgb: "#FB923C",
      xgbBandOpacity: 0.16,
      ecbRate: "#60A5FA",
      fedRate: "#FB923C",
      rateSpread: "#2DD4BF",
      tooltipBg: "#0F1115",
      tooltipBorder: "#262A34",
      tooltipText: "#F3F4F6",
      tooltipMuted: "#9CA3AF",
    };
  }

  return {
    grid: "#E7E5DD",
    axisLine: "#D4D1C7",
    tick: "#52525B",
    originLine: "#71717A",
    actual: "#18181B",
    sarima: "#1E3A8A",
    sarimaBandOpacity: 0.12,
    xgb: "#C2410C",
    xgbBandOpacity: 0.12,
    ecbRate: "#1E3A8A",
    fedRate: "#C2410C",
    rateSpread: "#0F766E",
    tooltipBg: "#FFFFFF",
    tooltipBorder: "#D4D1C7",
    tooltipText: "#18181B",
    tooltipMuted: "#52525B",
  };
}

export const CHART_TICK_STYLE = {
  fontSize: 11,
  fontFamily: "JetBrains Mono, ui-monospace, SFMono-Regular, monospace",
  fontVariantNumeric: "tabular-nums",
};
