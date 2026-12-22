import { describe, expect, it } from "vitest";
import fixture from "../../../e2e/fixtures/lokaliteter.json";
import { expandCompact } from "../data/expand";
import type { CompactPayload } from "../data/types";
import {
  countInBounds,
  defaultFilters,
  filterLayer,
  groupByLayer,
  inBounds,
  type FilterState,
} from "./filters";

const features = expandCompact(fixture as unknown as CompactPayload).features;
const groups = groupByLayer(features);

function names(key: keyof FilterState, filters: FilterState): Array<string | null> {
  return filterLayer(key, groups[key], filters).map((f) => f.properties.name ?? f.properties.id);
}

function allEnabled(): FilterState {
  const filters = defaultFilters();
  for (const key of Object.keys(filters) as Array<keyof FilterState>) filters[key].enabled = true;
  return filters;
}

describe("defaultFilters", () => {
  it("only shows burial mounds initially", () => {
    const filters = defaultFilters();
    expect(filters.gravhoeje.enabled).toBe(true);
    expect(filters.runesten.enabled).toBe(false);
    expect(filters.bynavne.enabled).toBe(false);
    expect(filters.kirker.enabled).toBe(false);
  });
});

describe("groupByLayer", () => {
  it("puts each site type in its own layer", () => {
    expect(groups.gravhoeje).toHaveLength(4);
    expect(groups.runesten).toHaveLength(3);
    expect(groups.bynavne).toHaveLength(5);
    expect(groups.kirker).toHaveLength(3);
  });
});

describe("filterLayer", () => {
  it("returns nothing for a disabled layer", () => {
    expect(filterLayer("runesten", groups.runesten, defaultFilters())).toEqual([]);
  });

  it("ignores sites of other types", () => {
    expect(filterLayer("kirker", features, allEnabled())).toHaveLength(3);
  });

  it("filters by period", () => {
    const filters = allEnabled();
    filters.gravhoeje.period = "stenalder";
    expect(filterLayer("gravhoeje", groups.gravhoeje, filters)).toHaveLength(2);
    filters.kirker.period = "middelalder";
    expect(names("kirker", filters)).toEqual(["Sct. Clemens"]);
  });

  it("filters burial mounds by protection", () => {
    const filters = allEnabled();
    filters.gravhoeje.protection = "protected";
    expect(filterLayer("gravhoeje", groups.gravhoeje, filters)).toHaveLength(2);
    filters.gravhoeje.protection = "unprotected";
    expect(filterLayer("gravhoeje", groups.gravhoeje, filters)).toHaveLength(2);
  });

  it("filters runestones by location role", () => {
    const filters = allEnabled();
    filters.runesten.location = "findspot";
    expect(names("runesten", filters)).toEqual(["Randbøl-sten"]);
  });

  it("filters placenames by suffix and confidence", () => {
    const filters = allEnabled();
    filters.bynavne.suffix = "dated";
    expect(names("bynavne", filters)).toEqual(["Odense", "Ålum", "Haverslev", "Kirkeby"]);
    filters.bynavne.suffix = "lev";
    expect(names("bynavne", filters)).toEqual(["Haverslev"]);
    filters.bynavne.suffix = "all";
    filters.bynavne.confidence = "medium";
    expect(names("bynavne", filters)).toEqual(["Odense", "Ålum", "Haverslev"]);
    filters.bynavne.confidence = "high";
    expect(names("bynavne", filters)).toEqual(["Odense", "Haverslev"]);
  });
});

describe("bounds", () => {
  const bounds = { west: 9, south: 55, east: 10, north: 56 };

  it("includes points on and inside the edges", () => {
    expect(inBounds([9.5, 55.5], bounds)).toBe(true);
    expect(inBounds([9, 56], bounds)).toBe(true);
    expect(inBounds([10.5, 55.5], bounds)).toBe(false);
    expect(inBounds([9.5, 56.5], bounds)).toBe(false);
  });

  it("handles bounds crossing the antimeridian", () => {
    expect(inBounds([179.5, 0], { west: 179, south: -1, east: -179, north: 1 })).toBe(true);
  });

  it("counts only features inside the viewport", () => {
    expect(countInBounds(features, null)).toBe(features.length);
    expect(countInBounds(groups.runesten, bounds)).toBe(2);
  });
});
