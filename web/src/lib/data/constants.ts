import type { Period } from "./types";

/** The only site type the map shows. Danish because it is part of the data contract. */
export const MOUND_TYPE = "gravhoej";

/** Period names in chronological order, as shown in the UI. */
export const PERIOD_NAMES: Record<Period, string> = {
  stenalder: "Stenalder",
  bronzealder: "Bronzealder",
  jernalder: "Jernalder",
  vikingetid: "Vikingetid",
  middelalder: "Middelalder",
  renaessance: "1536 og senere",
  ukendt: "Oldtid / ukendt",
};

/** Label of the "undated" choice in the period select. */
export const UNDATED_LABEL = "Ukendt / udateret";

export const PROTECTION_OPTIONS = [
  ["all", "Fredede og ikke-fredede"],
  ["protected", "Kun fredede"],
  ["unprotected", "Kun ikke-fredede"],
] as const;

/** Map and legend colours of burial mounds. */
export const MOUND_COLORS = {
  protected: "#9c563e",
  unprotected: "#b89466",
} as const;
