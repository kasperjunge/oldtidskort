import { readFileSync } from "node:fs";
import type { Page } from "@playwright/test";

const FIXTURE = readFileSync(new URL("./fixtures/lokaliteter.json", import.meta.url), "utf-8");

// 1x1 transparent PNG, served instead of OpenStreetMap tiles.
const BLANK_TILE = Buffer.from(
  "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII=",
  "base64",
);

/**
 * Makes the page deterministic and offline: the data file is the committed
 * fixture, map tiles are blank and other third-party requests (fonts) are
 * answered empty.
 */
export async function useFixtureData(page: Page): Promise<void> {
  await page.route("**/data/lokaliteter.json*", (route) =>
    route.fulfill({ contentType: "application/json", body: FIXTURE }),
  );
  await page.route(
    (url) => url.hostname !== "localhost",
    (route) => {
      const url = route.request().url();
      if (url.includes("tile.openstreetmap.org")) {
        return route.fulfill({ contentType: "image/png", body: BLANK_TILE });
      }
      const contentType = url.includes("fonts.googleapis.com") ? "text/css" : "text/plain";
      return route.fulfill({ contentType, body: "" });
    },
  );
}

/** Collects console errors, hydration warnings and uncaught exceptions. */
export function collectErrors(page: Page): string[] {
  const errors: string[] = [];
  page.on("console", (message) => {
    const hydration = message.type() === "warning" && /hydrat/i.test(message.text());
    if (message.type() === "error" || hydration) errors.push(message.text());
  });
  page.on("pageerror", (error) => errors.push(error.message));
  return errors;
}

/** Parses a Danish-formatted count such as "1.234". */
export function parseCount(text: string | null): number {
  return Number((text ?? "").replace(/\./g, ""));
}
