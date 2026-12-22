import { describe, expect, it } from "vitest";
import fixture from "../../../e2e/fixtures/lokaliteter.json";
import { expandCompact } from "../data/expand";
import type { CompactPayload } from "../data/types";
import {
  activeFilterCount,
  countInBounds,
  defaultFilters,
  filterMounds,
  inBounds,
  periodOptions,
} from "./filters";

const mounds = expandCompact(fixture as unknown as CompactPayload, "gravhoej").features;

describe("filterMounds", () => {
  it("shows every mound by default", () => {
    expect(filterMounds(mounds, defaultFilters())).toHaveLength(6);
  });

  it("filters by period", () => {
    const filters = { ...defaultFilters(), period: "stenalder" };
    expect(filterMounds(mounds, filters)).toHaveLength(3);
  });

  it("filters by protection", () => {
    expect(filterMounds(mounds, { ...defaultFilters(), protection: "protected" })).toHaveLength(4);
    expect(filterMounds(mounds, { ...defaultFilters(), protection: "unprotected" })).toHaveLength(
      2,
    );
  });

  it("combines filters", () => {
    const filters = { period: "stenalder", protection: "unprotected" };
    expect(filterMounds(mounds, filters).map((f) => f.properties.id)).toEqual([
      "fund_og_fortidsminder:1003",
    ]);
  });
});

describe("activeFilterCount", () => {
  it("counts filters that differ from the defaults", () => {
    expect(activeFilterCount(defaultFilters())).toBe(0);
    expect(activeFilterCount({ period: "jernalder", protection: "all" })).toBe(1);
    expect(activeFilterCount({ period: "jernalder", protection: "protected" })).toBe(2);
  });
});

describe("periodOptions", () => {
  it("lists only periods in the data, chronologically, with counts", () => {
    expect(periodOptions(mounds)).toEqual([
      ["all", "Alle perioder"],
      ["stenalder", "Stenalder (3)"],
      ["bronzealder", "Bronzealder (1)"],
      ["jernalder", "Jernalder (1)"],
      ["ukendt", "Ukendt / udateret (1)"],
    ]);
  });

  it("only offers 'all' before data has loaded", () => {
    expect(periodOptions([])).toEqual([["all", "Alle perioder"]]);
  });
});

describe("inBounds / countInBounds", () => {
  const jutland = { west: 8, south: 55.5, east: 10.5, north: 57.5 };

  it("checks points against bounds", () => {
    expect(inBounds([9.5, 56], jutland)).toBe(true);
    expect(inBounds([12, 55.7], jutland)).toBe(false);
  });

  it("handles bounds crossing the antimeridian", () => {
    expect(inBounds([179, 0], { west: 170, south: -10, east: -170, north: 10 })).toBe(true);
  });

  it("counts everything without bounds", () => {
    expect(countInBounds(mounds, null)).toBe(6);
    expect(countInBounds(mounds, jutland)).toBe(4);
  });
});
