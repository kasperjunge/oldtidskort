import {
  CONFIDENCE_NAMES,
  LOCATION_ROLES,
  PERIOD_NAMES,
  PLACE_RANKS,
  TYPE_NAMES,
} from "./constants";
import { parseDetails } from "./expand";
import type { SiteDetails } from "./types";

export const numberFormat = new Intl.NumberFormat("da-DK");

export function formatNumber(value: number): string {
  return numberFormat.format(value);
}

export type DetailRow = [label: string, value: string | null | undefined];

export interface DetailView {
  tag: string;
  title: string;
  rows: DetailRow[];
  linkText: string;
  linkHref: string;
}

/** Shape of the properties needed to describe a site (works for clicked MapLibre features too). */
export interface DescribableProperties {
  site_type: string;
  name?: string | null;
  description?: string | null;
  period?: string | null;
  period_raw?: string | null;
  url?: string | null;
  extra?: unknown;
  protected?: boolean | null;
  year_from?: number | null;
  year_to?: number | null;
}

const MISSING = "Ikke angivet";

export function displayValue(value: string | null | undefined): string {
  return value || MISSING;
}

function periodName(period: string | null | undefined): string | undefined {
  return period ? PERIOD_NAMES[period as keyof typeof PERIOD_NAMES] : undefined;
}

/** "ca. 200–800 e.Kr." from a year range, or null when neither end is known. */
export function formatYears(
  from: number | null | undefined,
  to: number | null | undefined,
): string | null {
  if (from == null && to == null) return null;
  return `ca. ${from ?? "?"}–${to ?? "?"} e.Kr.`;
}

export function detailRows(p: DescribableProperties, details: SiteDetails): DetailRow[] {
  if (p.site_type === "kirke") {
    return [
      ["Type", "Kirke / kapel"],
      ["Datering", p.period_raw],
      ["Trossamfund", details.denomination],
      ["Kilde", "OpenStreetMap"],
    ];
  }
  if (p.site_type === "runesten") {
    return [
      ["Type", "Runesten"],
      ["DR-nr.", details.katalognummer],
      ["Stedtype", details.location_role ? LOCATION_ROLES[details.location_role] : undefined],
      ["Sted", details.location_label],
      ["Sikkerhed", details.confidence],
      ["Metode", details.coordinate_method],
      [
        "Datastatus",
        details.review_status === "reviewed"
          ? "Kilderolle kontrolleret"
          : "Kræver individuel kontrol",
      ],
      [
        "Usikkerhed",
        details.uncertainty_m == null ? null : `ca. ${formatNumber(details.uncertainty_m)} m`,
      ],
      ["Vurdering", details.rationale],
    ];
  }
  if (p.site_type === "bynavn") {
    const dated = Boolean(details.suffix_label);
    return [
      ["Endelse", dated ? `${details.suffix_label} (-${details.suffix})` : "Ingen dateret endelse"],
      ["Betydning", details.gloss],
      ["Navnelag", dated ? periodName(p.period) : null],
      [
        "Datering",
        dated ? formatYears(p.year_from ?? details.year_from, p.year_to ?? details.year_to) : null,
      ],
      ["Sikkerhed", details.confidence ? CONFIDENCE_NAMES[details.confidence] : undefined],
      ["Bebyggelse", details.place_rank ? PLACE_RANKS[details.place_rank] : undefined],
      ["Indbyggere", details.population == null ? null : formatNumber(details.population)],
      ["Forbehold", "Endelsen daterer navnetypen, ikke nødvendigvis bebyggelsen."],
    ];
  }
  return [
    ["Type", details.anlaegsbetegnelse || p.description || "Gravhøj"],
    ["Datering", p.period_raw],
    ["Status", p.protected ? "Fredet" : "Ikke fredet"],
    ["Stednr.", details.stednr],
  ];
}

const SOURCE_LINKS: Record<string, [text: string, fallback: string]> = {
  runesten: ["Se posten på Wikidata ↗", "https://www.wikidata.org/"],
  bynavn: ["Se stedet i OpenStreetMap ↗", "https://www.openstreetmap.org/"],
  gravhoej: ["Se i Fund og Fortidsminder ↗", "https://www.kulturarv.dk/fundogfortidsminder/"],
};
const DEFAULT_LINK: [string, string] = ["Se kilden ↗", "https://www.openstreetmap.org/"];

/** Everything the detail panel shows for one site. */
export function describeSite(p: DescribableProperties): DetailView {
  const details = parseDetails(p.extra);
  const [linkText, fallback] = SOURCE_LINKS[p.site_type] ?? DEFAULT_LINK;
  const tag =
    p.site_type === "bynavn" && !details.suffix_label
      ? "Udateret navn"
      : periodName(p.period) || p.period_raw || "Ukendt periode";
  const title =
    p.name ||
    details.anlaegsbetegnelse ||
    TYPE_NAMES[p.site_type as keyof typeof TYPE_NAMES] ||
    "Historisk lokalitet";
  return { tag, title, rows: detailRows(p, details), linkText, linkHref: p.url || fallback };
}
