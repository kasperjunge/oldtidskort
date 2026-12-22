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

/** Expands the payload, keeping only rows of `siteType` when given. */
export function expandCompact(payload: CompactPayload, siteType?: string): SiteCollection {
  const rows = siteType ? payload.features.filter((row) => row[3] === siteType) : payload.features;
  return { type: "FeatureCollection", features: rows.map(expandRow) };
}
