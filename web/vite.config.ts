import { svelte } from "@sveltejs/vite-plugin-svelte";
import { defineConfig } from "vitest/config";

// `base: "./"` keeps every asset URL relative, so the build works both on
// GitHub Pages (served from /oldtidskort/) and from any local static server.
export default defineConfig({
  base: "./",
  plugins: [svelte()],
  build: {
    // maplibre-gl alone is ~800 kB minified; that is expected for this app.
    chunkSizeWarningLimit: 1200,
  },
  test: {
    include: ["src/**/*.test.ts"],
    environment: "node",
  },
});
