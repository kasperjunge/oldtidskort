import { CONFIDENCE_RANK, LAYERS, type LayerKey } from "../data/constants";
import type { SiteFeature, SiteProperties } from "../data/types";

/** "all" or a period key. */
export type PeriodFilter = string;

export interface MoundFilters {
  enabled: boolean;
  period: PeriodFilter;
  /** "all" | "protected" | "unprotected" */
  protection: string;
}

export interface RunestoneFilters {
  enabled: boolean;
  period: PeriodFilter;
  /** "all" or a runestone location role. */
  location: string;
}

export interface PlacenameFilters {
  enabled: boolean;
  period: PeriodFilter;
  /** "all" | "dated" | a suffix family. */
  suffix: string;
  /** "all" | "medium" | "high": minimum confidence of the dated suffix. */
  confidence: string;
}

export interface ChurchFilters {
  enabled: boolean;
  period: PeriodFilter;
}

export interface FilterState {
  gravhoeje: MoundFilters;
  runesten: RunestoneFilters;
  bynavne: PlacenameFilters;
  kirker: ChurchFilters;
}

export function defaultFilters(): FilterState {
  return {
    gravhoeje: { enabled: LAYERS.gravhoeje.enabledByDefault, period: "all", protection: "all" },
    runesten: { enabled: LAYERS.runesten.enabledByDefault, period: "all", location: "all" },
    bynavne: {
      enabled: LAYERS.bynavne.enabledByDefault,
      period: "all",
      suffix: "all",
      confidence: "all",
    },
    kirker: { enabled: LAYERS.kirker.enabledByDefault, period: "all" },
  };
}

function matchesMound(p: SiteProperties, f: MoundFilters): boolean {
  return f.protection === "all" || p.protected === (f.protection === "protected");
}

function matchesRunestone(p: SiteProperties, f: RunestoneFilters): boolean {
  return f.location === "all" || p.location_role === f.location;
}

function matchesPlacename(p: SiteProperties, f: PlacenameFilters): boolean {
  if (f.suffix === "dated" && !p.suffix_family) return false;
  if (f.suffix !== "all" && f.suffix !== "dated" && p.suffix_family !== f.suffix) return false;
  if (
    f.confidence !== "all" &&
    (CONFIDENCE_RANK[p.confidence ?? ""] ?? 0) < (CONFIDENCE_RANK[f.confidence] ?? 0)
  ) {
    return false;
  }
  return true;
}

/** Whether a site of the layer's own type passes that layer's filters (ignores `enabled`). */
export function matchesLayerFilters(
  key: LayerKey,
  p: SiteProperties,
  filters: FilterState,
): boolean {
  const period = filters[key].period;
  if (period !== "all" && p.period !== period) return false;
  switch (key) {
    case "gravhoeje":
      return matchesMound(p, filters.gravhoeje);
    case "runesten":
      return matchesRunestone(p, filters.runesten);
    case "bynavne":
      return matchesPlacename(p, filters.bynavne);
    case "kirker":
      return true;
  }
}

/** Splits all sites into one list per layer, so filtering only scans the layer's own sites. */
export function groupByLayer(features: readonly SiteFeature[]): Record<LayerKey, SiteFeature[]> {
  const groups: Record<LayerKey, SiteFeature[]> = {
    gravhoeje: [],
    runesten: [],
    bynavne: [],
    kirker: [],
  };
  const keyByType = new Map(Object.values(LAYERS).map((layer) => [layer.siteType, layer.key]));
  for (const feature of features) {
    const key = keyByType.get(feature.properties.site_type);
    if (key) groups[key].push(feature);
  }
  return groups;
}

/** The sites a layer draws: none when the layer is switched off. */
export function filterLayer(
  key: LayerKey,
  features: readonly SiteFeature[],
  filters: FilterState,
): SiteFeature[] {
  if (!filters[key].enabled) return [];
  const siteType = LAYERS[key].siteType;
  return features.filter(
    (feature) =>
      feature.properties.site_type === siteType &&
      matchesLayerFilters(key, feature.properties, filters),
  );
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
