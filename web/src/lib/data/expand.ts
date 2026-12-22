import { DATA_FORMAT } from "./types";
import type {
  CompactPayload,
  CompactRow,
  SiteCollection,
  SiteDetails,
  SiteFeature,
  SiteProperties,
} from "./types";

/**
 * Parses `extra`. MapLibre serialises nested objects to JSON strings when it
 * returns features from a click, so both shapes must be accepted.
 */
export function parseDetails(extra: unknown): SiteDetails {
  if (extra && typeof extra === "object") return extra as SiteDetails;
  if (typeof extra !== "string" || extra === "") return {};
  try {
    const parsed: unknown = JSON.parse(extra);
    return parsed && typeof parsed === "object" ? (parsed as SiteDetails) : {};
  } catch {
    return {};
  }
}

/** Expands one compact row into a GeoJSON feature with flattened filter fields. */
export function expandRow(row: CompactRow): SiteFeature {
  const [lon, lat, id, siteType, name, description, period, periodRaw, url, extra, municipality] =
    row;
  const details = parseDetails(extra);
  const properties: SiteProperties = {
    id,
    source_id: id,
    site_type: siteType,
    name,
    description,
    period,
    period_raw: periodRaw,
    url,
    extra: details,
    municipality,
    protected: siteType === "gravhoej" ? Boolean(details.fredet) : null,
    location_role: details.location_role || null,
    suffix_family: details.suffix_family || null,
    suffix_label: details.suffix_label || null,
    confidence: details.confidence || null,
  };
  return { type: "Feature", geometry: { type: "Point", coordinates: [lon, lat] }, properties };
}

export function isCompactPayload(payload: unknown): payload is CompactPayload {
  return (
    !!payload &&
    typeof payload === "object" &&
    (payload as { format?: unknown }).format === DATA_FORMAT &&
    Array.isArray((payload as { features?: unknown }).features)
  );
}

export function expandCompact(payload: CompactPayload): SiteCollection {
  return { type: "FeatureCollection", features: payload.features.map(expandRow) };
}

/**
 * The suffix select is built from the data, so the curated dataset is the
 * single source of truth. Returns [family, label] pairs sorted by Danish label.
 */
export function suffixOptions(features: readonly SiteFeature[]): Array<[string, string]> {
  const labels = new Map<string, string>();
  for (const { properties: p } of features) {
    if (p.site_type === "bynavn" && p.suffix_family) {
      labels.set(p.suffix_family, p.suffix_label ?? p.suffix_family);
    }
  }
  return [...labels].sort((a, b) => a[1].localeCompare(b[1], "da"));
}
