import { PERIOD_NAMES } from "./constants";
import { parseDetails } from "./expand";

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
  municipality?: string | null;
  extra?: unknown;
  protected?: boolean | null;
}

const MISSING = "Ikke angivet";
const REGISTRY_URL = "https://www.kulturarv.dk/fundogfortidsminder/";

export function displayValue(value: string | null | undefined): string {
  return value || MISSING;
}

function periodName(period: string | null | undefined): string | undefined {
  return period ? PERIOD_NAMES[period as keyof typeof PERIOD_NAMES] : undefined;
}

/** Everything the detail panel shows for one burial mound. */
export function describeSite(p: DescribableProperties): DetailView {
  const details = parseDetails(p.extra);
  const type = details.anlaegsbetegnelse || p.description || "Gravhøj";
  const rows: DetailRow[] = [
    ["Type", type],
    ["Datering", p.period_raw],
    ["Status", p.protected ? "Fredet" : "Ikke fredet"],
    ["Stednr.", details.stednr],
  ];
  if (p.municipality) rows.push(["Kommune", p.municipality]);
  return {
    tag: periodName(p.period) || p.period_raw || "Ukendt periode",
    title: p.name || type,
    rows,
    linkText: "Se i Fund og Fortidsminder ↗",
    linkHref: p.url || REGISTRY_URL,
  };
}
