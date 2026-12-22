import { MOUND_TYPE } from "./constants";
import { expandCompact, isCompactPayload } from "./expand";
import type { SiteCollection } from "./types";

/** Relative so it works under any base path (GitHub Pages serves from /oldtidskort/). */
export const DATA_URL = "./data/lokaliteter.json";

export async function loadSites(fetcher: typeof fetch = fetch): Promise<SiteCollection> {
  const response = await fetcher(DATA_URL);
  if (!response.ok) throw new Error(`Could not load ${DATA_URL}: HTTP ${response.status}`);
  const payload: unknown = await response.json();
  if (!isCompactPayload(payload)) throw new Error(`${DATA_URL} is not in the expected format`);
  // The data file may hold other site types too; the map shows burial mounds only.
  return expandCompact(payload, MOUND_TYPE);
}
