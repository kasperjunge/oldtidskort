import { PERIOD_NAMES, UNDATED_LABEL } from "../data/constants";
import { formatNumber } from "../data/format";
import type { Period, SiteFeature } from "../data/types";

export interface MoundFilters {
  /** "all" or a period key. */
  period: string;
  /** "all" | "protected" | "unprotected" */
  protection: string;
}

export function defaultFilters(): MoundFilters {
  return { period: "all", protection: "all" };
}

/** Number of filters that differ from the defaults (shown on the mobile filter button). */
export function activeFilterCount(filters: MoundFilters): number {
  const defaults = defaultFilters();
  return (Object.keys(defaults) as Array<keyof MoundFilters>).filter(
    (key) => filters[key] !== defaults[key],
  ).length;
}

export function matchesFilters(feature: SiteFeature, filters: MoundFilters): boolean {
  const p = feature.properties;
  if (filters.period !== "all" && p.period !== filters.period) return false;
  return filters.protection === "all" || p.protected === (filters.protection === "protected");
}

export function filterMounds(
  features: readonly SiteFeature[],
  filters: MoundFilters,
): SiteFeature[] {
  return features.filter((feature) => matchesFilters(feature, filters));
}

/**
 * Period select options built from the data: only periods that occur, in
 * chronological order, with their counts (e.g. "Stenalder (12.942)").
 */
export function periodOptions(
  features: readonly SiteFeature[],
): Array<[value: string, label: string]> {
  const counts = new Map<string, number>();
  for (const { properties } of features) {
    counts.set(properties.period, (counts.get(properties.period) ?? 0) + 1);
  }
  const options: Array<[string, string]> = [["all", "Alle perioder"]];
  for (const period of Object.keys(PERIOD_NAMES) as Period[]) {
    const count = counts.get(period);
    if (!count) continue;
    const label = period === "ukendt" ? UNDATED_LABEL : PERIOD_NAMES[period];
    options.push([period, `${label} (${formatNumber(count)})`]);
  }
  return options;
}

export interface Bounds {
  west: number;
  south: number;
  east: number;
  north: number;
}

/** Same semantics as MapLibre's `LngLatBounds.contains` for non-wrapping bounds. */
export function inBounds([lon, lat]: [number, number], b: Bounds): boolean {
  const lonOk = b.west <= b.east ? lon >= b.west && lon <= b.east : lon >= b.west || lon <= b.east;
  return lonOk && lat >= b.south && lat <= b.north;
}

export function countInBounds(features: readonly SiteFeature[], bounds: Bounds | null): number {
  if (!bounds) return features.length;
  let count = 0;
  for (const feature of features) if (inBounds(feature.geometry.coordinates, bounds)) count++;
  return count;
}
