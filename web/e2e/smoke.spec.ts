import { expect, test, type Page } from "@playwright/test";
import { collectErrors, useFixtureData } from "./helpers";

/** Initial map view on wide screens (src/lib/map/style.ts). */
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

async function openFixture(page: Page): Promise<string[]> {
  const errors = collectErrors(page);
  await useFixtureData(page);
  await page.goto("./");
  return errors;
}

test.describe("desktop", () => {
  let errors: string[];

  test.beforeEach(async ({ page }) => {
    errors = await openFixture(page);
    // The fixture also holds a runestone, which the map must ignore.
    await expect(page.locator("#total-count")).toHaveText("6 registrerede gravhøje i hele Danmark");
  });

  test.afterEach(() => {
    expect(errors).toEqual([]);
  });

  test("loads with the map and the burial mounds", async ({ page }) => {
    await expect(page).toHaveTitle(/Oldtidskort/);
    await expect(page.locator("#map canvas.maplibregl-canvas")).toBeVisible();
    await expect(page.locator("#loading")).toHaveCount(0);
    await expect(page.locator("#visible-count")).toHaveText("6");
    await expect(page.locator("#sheet-toggle")).toBeHidden();
    await expect(page.locator('[role="tab"]')).toHaveCount(0);
  });

  test("filters change the count and can be reset", async ({ page }) => {
    await expect(page.locator("#period option")).toHaveText([
      "Alle perioder",
      "Stenalder (3)",
      "Bronzealder (1)",
      "Jernalder (1)",
      "Ukendt / udateret (1)",
    ]);
    await page.locator("#period").selectOption("stenalder");
    await expect(page.locator("#visible-count")).toHaveText("3");
    await page.locator("#protection").selectOption("unprotected");
    await expect(page.locator("#visible-count")).toHaveText("1");

    await page.locator("#reset-filters").click();
    await expect(page.locator("#visible-count")).toHaveText("6");
    await expect(page.locator("#period")).toHaveValue("all");
    await expect(page.locator("#reset-filters")).toHaveCount(0);
  });

  test("clicking a mound opens its details", async ({ page }) => {
    const box = await page.locator("#map canvas").boundingBox();
    if (!box) throw new Error("map canvas has no size");
    // Kongehøj; the click lands a few pixels off to exercise the tap tolerance.
    const [dx, dy] = offsetFromCenter([9.52, 56.05]);
    const point = { x: box.x + box.width / 2 + dx + 6, y: box.y + box.height / 2 + dy - 5 };
    // The GeoJSON source is tiled in a worker, so retry until the site is clickable.
    await expect(async () => {
      await page.mouse.click(point.x, point.y);
      await expect(page.locator("#detail-title")).toHaveText("Kongehøj", { timeout: 500 });
    }).toPass({ timeout: 10_000 });
    await expect(page.locator("#detail-fields")).toContainText("Fredet");
    await expect(page.locator("#detail-link")).toHaveAttribute(
      "href",
      "https://www.kulturarv.dk/fundogfortidsminder/Lokalitet/1001",
    );
    await page.keyboard.press("Escape");
    await expect(page.locator("#detail")).toHaveCount(0);
  });
});

test.describe("mobile", () => {
  test.use({ viewport: { width: 390, height: 844 }, hasTouch: true, isMobile: true });

  test("shows a full-screen map with a bottom sheet for filters", async ({ page }) => {
    const errors = await openFixture(page);
    const toggle = page.locator("#sheet-toggle");
    await expect(toggle).toBeVisible();
    await expect(page.locator("#sheet-count")).toHaveText("6");
    await expect(page.locator("#period")).toBeHidden();

    // The map takes the whole screen above the collapsed sheet.
    const map = await page.locator("#map").boundingBox();
    const bar = await toggle.boundingBox();
    if (!map || !bar) throw new Error("layout has no size");
    expect(map.height).toBeGreaterThan(700);
    expect(map.y + map.height).toBeLessThanOrEqual(bar.y + 1);

    await toggle.tap();
    await expect(toggle).toHaveAttribute("aria-expanded", "true");
    await expect(page.locator("#period")).toBeVisible();
    // 16px selects stop iOS from zooming in on focus.
    expect(await page.locator("#period").evaluate((el) => getComputedStyle(el).fontSize)).toBe(
      "16px",
    );
    await page.locator("#period").selectOption("stenalder");
    await expect(page.locator("#sheet-count")).toHaveText("3");

    await toggle.tap();
    await expect(page.locator("#period")).toBeHidden();
    await expect(toggle.locator(".badge")).toHaveText("1");
    expect(errors).toEqual([]);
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
    await expect(page.getByText("Næsten 100.000 registrerede gravhøje")).toBeVisible();
    await expect(
      page.locator('a[href*="github.com/kasperjunge/oldtidskort"]').first(),
    ).toBeAttached();
  });
});
