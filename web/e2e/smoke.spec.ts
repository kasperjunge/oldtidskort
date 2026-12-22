import { expect, test, type Page } from "@playwright/test";
import { collectErrors, parseCount, useFixtureData } from "./helpers";

/** Initial map view (src/lib/map/style.ts). */
const CENTER: [number, number] = [10.3, 56.15];
const ZOOM = 6.25;

/** Web Mercator pixel offset of a coordinate from the initial map centre. */
function offsetFromCenter([lon, lat]: [number, number]): [number, number] {
  const worldSize = 512 * 2 ** ZOOM;
  const project = ([x, y]: [number, number]): [number, number] => [
    ((x + 180) / 360) * worldSize,
    ((1 - Math.log(Math.tan(Math.PI / 4 + (y * Math.PI) / 360)) / Math.PI) / 2) * worldSize,
  ];
  const [cx, cy] = project(CENTER);
  const [px, py] = project([lon, lat]);
  return [px - cx, py - cy];
}

async function count(page: Page, selector: string): Promise<number> {
  return parseCount(await page.locator(selector).textContent());
}

test.describe("map", () => {
  let errors: string[];

  test.beforeEach(async ({ page }) => {
    errors = collectErrors(page);
    await useFixtureData(page);
    await page.goto("./");
    await expect(page.locator("#total-count")).toHaveText("15 registreringer i hele Danmark");
  });

  test.afterEach(() => {
    expect(errors).toEqual([]);
  });

  test("loads with the map and burial mounds shown", async ({ page }) => {
    await expect(page).toHaveTitle(/Oldtidskort/);
    await expect(page.locator("#map canvas.maplibregl-canvas")).toBeVisible();
    await expect(page.locator("#loading")).toHaveCount(0);
    await expect(page.locator("#count-gravhoeje")).toHaveText("4");
    await expect(page.locator("#visible-count")).toHaveText("4");
    await expect(page.locator("#tab-gravhoeje .tab-status")).toHaveText("Til");
    await expect(page.locator("#tab-runesten .tab-status")).toHaveText("Fra");
  });

  test("switches tabs and keeps each tab's filter state", async ({ page }) => {
    for (const key of ["runesten", "bynavne", "kirker", "gravhoeje"]) {
      await page.locator(`#tab-${key}`).click();
      await expect(page.locator(`#tab-${key}`)).toHaveAttribute("aria-selected", "true");
      await expect(page.locator(`#panel-${key}`)).toBeVisible();
      await expect(page.locator('[role="tabpanel"]:visible')).toHaveCount(1);
    }

    await page.locator("#protection").selectOption("protected");
    await page.locator("#tab-kirker").click();
    await page.locator("#tab-gravhoeje").click();
    await expect(page.locator("#protection")).toHaveValue("protected");
  });

  test("supports keyboard navigation between tabs", async ({ page }) => {
    await page.locator("#tab-gravhoeje").focus();
    await page.keyboard.press("ArrowRight");
    await expect(page.locator("#tab-runesten")).toBeFocused();
    await expect(page.locator("#panel-runesten")).toBeVisible();
    await page.keyboard.press("End");
    await expect(page.locator("#tab-kirker")).toBeFocused();
    await page.keyboard.press("Home");
    await expect(page.locator("#tab-gravhoeje")).toHaveAttribute("aria-selected", "true");
  });

  test("toggling a layer changes the counts", async ({ page }) => {
    await page.locator("#tab-runesten").click();
    await page.locator("#layer-runesten").check();
    await expect(page.locator("#tab-runesten .tab-status")).toHaveText("Til");
    await expect(page.locator("#count-runesten")).toHaveText("3");
    await expect(page.locator("#visible-count")).toHaveText("7");

    await page.locator("#tab-gravhoeje").click();
    await page.locator("#layer-gravhoeje").uncheck();
    await expect(page.locator("#count-gravhoeje")).toHaveText("0");
    await expect(page.locator("#visible-count")).toHaveText("3");
  });

  test("filters change the counts", async ({ page }) => {
    await page.locator("#period-gravhoeje").selectOption("stenalder");
    await expect(page.locator("#count-gravhoeje")).toHaveText("2");
    await page.locator("#period-gravhoeje").selectOption("all");
    await page.locator("#protection").selectOption("protected");
    await expect(page.locator("#count-gravhoeje")).toHaveText("2");

    await page.locator("#tab-bynavne").click();
    await page.locator("#layer-bynavne").check();
    await expect(page.locator("#count-bynavne")).toHaveText("5");
    // Suffix options are built from the data.
    await expect(page.locator("#suffix option")).toHaveText([
      "Alle bynavne",
      "Kun daterede endelser",
      "-by",
      "-lev",
      "-um",
      "-vi / -ve",
    ]);
    await page.locator("#suffix").selectOption("dated");
    await expect(page.locator("#count-bynavne")).toHaveText("4");
    await page.locator("#suffix-confidence").selectOption("high");
    await expect(page.locator("#count-bynavne")).toHaveText("2");
    expect(await count(page, "#visible-count")).toBe(4);
  });

  test("clicking a site opens its details", async ({ page }) => {
    await page.locator("#tab-kirker").click();
    await page.locator("#layer-kirker").check();
    await expect(page.locator("#count-kirker")).toHaveText("3");

    // Click where Hobro Kirke is drawn in the initial view.
    const box = await page.locator("#map canvas").boundingBox();
    if (!box) throw new Error("map canvas has no size");
    const [dx, dy] = offsetFromCenter([9.97, 56.85]);
    const point = { x: box.x + box.width / 2 + dx, y: box.y + box.height / 2 + dy };
    // The GeoJSON source is tiled in a worker, so retry until the site is clickable.
    await expect(async () => {
      await page.mouse.click(point.x, point.y);
      await expect(page.locator("#detail-title")).toHaveText("Hobro Kirke", { timeout: 500 });
    }).toPass({ timeout: 10_000 });
    await expect(page.locator("#detail-link")).toHaveAttribute(
      "href",
      "https://www.openstreetmap.org/way/1",
    );
    await page.locator("#detail-close").click();
    await expect(page.locator("#detail")).toHaveCount(0);
  });
});

test("shows an error when the data cannot be loaded", async ({ page }) => {
  await useFixtureData(page);
  await page.route("**/data/lokaliteter.json*", (route) => route.fulfill({ status: 404 }));
  await page.goto("./");
  await expect(page.locator("#error")).toContainText("Kortdata kunne ikke indlæses");
  await expect(page.locator("#loading")).toHaveCount(0);
});

test.describe("without JavaScript", () => {
  test.use({ javaScriptEnabled: false });

  test("serves the prerendered panel text and links", async ({ page }) => {
    await page.goto("./");
    await expect(page.locator("h1")).toHaveText(/Oldtiden\s*i landskabet/);
    await expect(page.getByText("Udforsk sporene i landskabet.")).toBeVisible();
    await expect(page.locator("#tab-gravhoeje")).toHaveText(/Gravhøje/);
    await expect(
      page.locator('a[href*="github.com/kasperjunge/oldtidskort"]').first(),
    ).toBeAttached();
  });
});
