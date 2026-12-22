/** Data contract shared with the Python pipeline (`oldtidskort site data`). */

export const DATA_FORMAT = "oldtidskort-v2";

/** `site_type` values. Danish because they are part of the data contract. */
export type SiteType = "gravhoej" | "runesten" | "bynavn" | "kirke";

/** `period` keys. Danish because they are part of the data contract. */
export type Period =
  | "stenalder"
  | "bronzealder"
  | "jernalder"
  | "vikingetid"
  | "middelalder"
  | "renaessance"
  | "ukendt";

/** Source-specific details (`extra` in the GeoJSON). All keys are optional. */
export interface SiteDetails {
  // Fund og Fortidsminder (burial mounds)
  anlaegsbetegnelse?: string | null;
  fredet?: boolean | null;
  stednr?: string | null;
  // Runestones
  katalognummer?: string | null;
  location_role?: string | null;
  location_label?: string | null;
  confidence?: string | null;
  coordinate_method?: string | null;
  review_status?: string | null;
  uncertainty_m?: number | null;
  rationale?: string | null;
  // Placenames
  suffix?: string | null;
  suffix_family?: string | null;
  suffix_label?: string | null;
  horizon?: string | null;
  gloss?: string | null;
  place_rank?: string | null;
  population?: number | null;
  year_from?: number | null;
  year_to?: number | null;
  // Churches
  denomination?: string | null;
  heritage?: string | null;
  wikidata?: string | null;
  [key: string]: unknown;
}

/**
 * One compact row:
 * [lon, lat, id, site_type, name, description, period, period_raw, url, details, municipality]
 */
export type CompactRow = [
  lon: number,
  lat: number,
  id: string,
  siteType: SiteType,
  name: string | null,
  description: string | null,
  period: string,
  periodRaw: string | null,
  url: string | null,
  details: SiteDetails | null,
  municipality: string | null,
];

export interface CompactPayload {
  format: typeof DATA_FORMAT;
  features: CompactRow[];
}

/** Feature properties after expansion and flattening of the fields filters use. */
export interface SiteProperties {
  id: string;
  source_id: string;
  site_type: SiteType;
  name: string | null;
  description: string | null;
  period: string;
  period_raw: string | null;
  url: string | null;
  extra: SiteDetails;
  municipality: string | null;
  // Flattened from `extra` so MapLibre expressions and filters can use them.
  protected: boolean | null;
  location_role: string | null;
  suffix_family: string | null;
  suffix_label: string | null;
  confidence: string | null;
  year_from?: number | null;
  year_to?: number | null;
}

export interface SiteFeature {
  type: "Feature";
  geometry: { type: "Point"; coordinates: [number, number] };
  properties: SiteProperties;
}

export interface SiteCollection {
  type: "FeatureCollection";
  features: SiteFeature[];
}
