import type { Period, SiteType } from "./types";

/** Keys of the four map layers, in tab order. */
export const LAYER_KEYS = ["gravhoeje", "runesten", "bynavne", "kirker"] as const;
export type LayerKey = (typeof LAYER_KEYS)[number];

export interface LayerDefinition {
  key: LayerKey;
  siteType: SiteType;
  /** Danish UI label. */
  label: string;
  /** CSS modifier for the legend dot. */
  legend: "mound" | "runestone" | "placename" | "church";
  /** Whether the panel's on/off row shows the legend dot (the church row never had one). */
  panelLegend: boolean;
  /** MapLibre layer ids drawn from this layer's source. */
  mapLayers: string[];
  enabledByDefault: boolean;
}

export const LAYERS: Record<LayerKey, LayerDefinition> = {
  gravhoeje: {
    key: "gravhoeje",
    siteType: "gravhoej",
    label: "Gravhøje",
    legend: "mound",
    panelLegend: true,
    mapLayers: ["mounds"],
    enabledByDefault: true,
  },
  runesten: {
    key: "runesten",
    siteType: "runesten",
    label: "Runesten",
    legend: "runestone",
    panelLegend: true,
    mapLayers: ["runestones"],
    enabledByDefault: false,
  },
  bynavne: {
    key: "bynavne",
    siteType: "bynavn",
    label: "Bynavne",
    legend: "placename",
    panelLegend: true,
    mapLayers: ["placename-dots", "placename-labels"],
    enabledByDefault: false,
  },
  kirker: {
    key: "kirker",
    siteType: "kirke",
    label: "Kirker",
    legend: "church",
    panelLegend: false,
    mapLayers: ["churches"],
    enabledByDefault: false,
  },
};

/** Period names shown in the detail panel. */
export const PERIOD_NAMES: Record<Period, string> = {
  stenalder: "Stenalder",
  bronzealder: "Bronzealder",
  jernalder: "Jernalder",
  vikingetid: "Vikingetid",
  middelalder: "Middelalder",
  renaessance: "1536 og senere",
  ukendt: "Oldtid / ukendt",
};

/** Options of every layer's period select. */
export const PERIOD_OPTIONS: ReadonlyArray<[value: Period | "all", label: string]> = [
  ["all", "Alle perioder"],
  ["stenalder", "Stenalder"],
  ["bronzealder", "Bronzealder"],
  ["jernalder", "Jernalder"],
  ["vikingetid", "Vikingetid"],
  ["middelalder", "Middelalder"],
  ["renaessance", "1536 og senere"],
  ["ukendt", "Ukendt / udateret"],
];

export const TYPE_NAMES: Record<SiteType, string> = {
  gravhoej: "Gravhøj",
  runesten: "Runesten",
  bynavn: "Bynavn",
  kirke: "Kirke",
};

/** Runestone location roles, as shown in the detail panel. */
export const LOCATION_ROLES: Record<string, string> = {
  earliest_known_location: "Ældst kendte sted",
  findspot: "Fundsted",
  original_location: "Oprindeligt sted",
  current_location: "Nuværende placering",
};

export const PROTECTION_OPTIONS = [
  ["all", "Fredede og ikke-fredede"],
  ["protected", "Kun fredede"],
  ["unprotected", "Kun ikke-fredede"],
] as const;

export const LOCATION_OPTIONS = [
  ["all", "Alle stedvurderinger"],
  ["earliest_known_location", "Ældst kendte sted"],
  ["current_location", "Nuværende placering"],
  ["findspot", "Dokumenteret fundsted"],
  ["original_location", "Dokumenteret oprindeligt sted"],
] as const;

export const CONFIDENCE_OPTIONS = [
  ["all", "Alle dateringer"],
  ["medium", "Kun veletablerede og anerkendte"],
  ["high", "Kun veletablerede"],
] as const;

export const CONFIDENCE_NAMES: Record<string, string> = {
  high: "Veletableret navnelag",
  medium: "Anerkendt, men usikkert afgrænset",
  low: "Bruges også i unge navne",
};

export const CONFIDENCE_RANK: Record<string, number> = { high: 3, medium: 2, low: 1 };

export const PLACE_RANKS: Record<string, string> = {
  city: "By",
  town: "Købstad / større by",
  village: "Landsby",
  hamlet: "Lille bebyggelse",
  suburb: "Bydel",
};

/** Placenames are coloured by period so they can be read against the finds' chronology. */
export const PERIOD_COLORS = {
  jernalder: "#6f5f92",
  vikingetid: "#a8762a",
  middelalder: "#4f7a52",
  ukendt: "#8b8579",
} as const;
