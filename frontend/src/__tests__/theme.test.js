import { describe, expect, it } from "vitest";
import { getChartTheme, resolveInitialTheme } from "../utils/theme";

describe("theme utilities", () => {
  it("prioritizes persisted theme over system preference", () => {
    expect(resolveInitialTheme({ savedTheme: "light", prefersDark: true })).toBe("light");
    expect(resolveInitialTheme({ savedTheme: "dark", prefersDark: false })).toBe("dark");
  });

  it("falls back to system preference when no valid theme is persisted", () => {
    expect(resolveInitialTheme({ savedTheme: null, prefersDark: true })).toBe("dark");
    expect(resolveInitialTheme({ savedTheme: null, prefersDark: false })).toBe("light");
    expect(resolveInitialTheme({ savedTheme: "invalid", prefersDark: true })).toBe("dark");
  });

  it("returns institutional light and dark chart palettes", () => {
    const light = getChartTheme(false);
    const dark = getChartTheme(true);

    expect(light.sarima).toBe("#1E3A8A");
    expect(light.xgb).toBe("#C2410C");
    expect(light.actual).toBe("#18181B");

    expect(dark.grid).toBe("#262A34");
    expect(dark.actual).toBe("#F3F4F6");
    expect(dark.sarima).not.toBe(light.sarima);
    expect(dark.xgb).not.toBe(light.xgb);
  });
});
