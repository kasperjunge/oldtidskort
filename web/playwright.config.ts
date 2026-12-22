import { defineConfig, devices } from "@playwright/test";

// A dedicated port (not Vite's default 4173) so a running `make preview` of an
// older build is never mistaken for the server under test.
const PORT = 4317;

// The smoke test runs against the production build (`vite preview`). Map data
// comes from the committed fixture via route interception (see e2e/helpers.ts),
// so CI never needs the real dataset.
export default defineConfig({
  testDir: "e2e",
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? [["github"], ["list"]] : "list",
  use: {
    baseURL: `http://localhost:${PORT}/`,
    trace: "on-first-retry",
  },
  projects: [
    {
      name: "chromium",
      use: {
        ...devices["Desktop Chrome"],
        viewport: { width: 1440, height: 900 },
        // MapLibre needs WebGL; headless Chromium provides it through SwiftShader.
        launchOptions: { args: ["--enable-unsafe-swiftshader", "--use-angle=swiftshader"] },
      },
    },
  ],
  webServer: {
    // --bypass-lock: allow this preview to run next to a developer's `make preview`.
    command: `npm run build && npm run preview -- --port ${PORT} --strictPort --bypass-lock`,
    url: `http://localhost:${PORT}/`,
    reuseExistingServer: false,
    timeout: 120_000,
  },
});
