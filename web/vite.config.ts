import { svelte } from "@sveltejs/vite-plugin-svelte";
import { createServer, type Plugin } from "vite";
import { defineConfig } from "vitest/config";

const APP_MARKER = "<!--app-->";

/**
 * Prerenders App.svelte into index.html at build time, so crawlers, link
 * previews and clients without JavaScript get the heading, intro, filters and
 * links, and the panel paints before the bundle has loaded. `src/main.ts`
 * hydrates the markup. The dev server keeps the empty marker and mounts.
 */
function prerender(): Plugin {
  return {
    name: "oldtidskort-prerender",
    apply: "build",
    async transformIndexHtml(html) {
      // A separate SSR-only Vite server compiles the components for the server.
      const server = await createServer({
        configFile: false,
        root: import.meta.dirname,
        logLevel: "error",
        plugins: [svelte()],
        server: { middlewareMode: true, hmr: false, ws: false },
        appType: "custom",
      });
      try {
        const { render } = (await server.ssrLoadModule(
          "svelte/server",
        )) as typeof import("svelte/server");
        const { default: App } = (await server.ssrLoadModule(
          "/src/App.svelte",
        )) as typeof import("./src/App.svelte");
        const { body } = render(App);
        if (!html.includes(APP_MARKER)) throw new Error(`index.html lacks ${APP_MARKER}`);
        return html.replace(APP_MARKER, body);
      } finally {
        await server.close();
      }
    },
  };
}

// `base: "./"` keeps every asset URL relative, so the build works both on
// GitHub Pages (served from /oldtidskort/) and from any local static server.
export default defineConfig({
  base: "./",
  plugins: [svelte(), prerender()],
  build: {
    // maplibre-gl alone is ~800 kB minified; that is expected for this app.
    chunkSizeWarningLimit: 1200,
  },
  test: {
    include: ["src/**/*.test.ts"],
    environment: "node",
  },
});
