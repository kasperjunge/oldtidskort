import { describe, expect, it } from "vitest";
import fixture from "../../../e2e/fixtures/lokaliteter.json";
import { expandCompact, expandRow, isCompactPayload, parseDetails } from "./expand";
import type { CompactPayload, CompactRow } from "./types";

const payload = fixture as unknown as CompactPayload;

const moundRow: CompactRow = [
  9.5,
  56.1,
  "fund_og_fortidsminder:1",
  "gravhoej",
  "Kongehøj",
  "Rundhøj",
  "bronzealder",
  "Bronzealder",
  "https://example.org/1",
  { anlaegsbetegnelse: "Rundhøj", fredet: true, stednr: "1-2" },
  "Silkeborg",
];

describe("expandRow", () => {
  it("maps the compact row layout to GeoJSON properties", () => {
    const feature = expandRow(moundRow);
    expect(feature.geometry).toEqual({ type: "Point", coordinates: [9.5, 56.1] });
    expect(feature.properties).toMatchObject({
      id: "fund_og_fortidsminder:1",
      source_id: "fund_og_fortidsminder:1",
      site_type: "gravhoej",
      name: "Kongehøj",
      description: "Rundhøj",
      period: "bronzealder",
      period_raw: "Bronzealder",
      url: "https://example.org/1",
      municipality: "Silkeborg",
      protected: true,
    });
  });

  it("only marks burial mounds as protected or not", () => {
    const row: CompactRow = [
      10,
      55,
      "r:1",
      "runesten",
      "Sten",
      null,
      "vikingetid",
      null,
      null,
      null,
      null,
    ];
    expect(expandRow(row).properties.protected).toBeNull();
  });

  it("treats a missing details object as empty", () => {
    const row = [...moundRow] as CompactRow;
    row[9] = null;
    const p = expandRow(row).properties;
    expect(p.extra).toEqual({});
    expect(p.protected).toBe(false);
  });
});

describe("parseDetails", () => {
  it("accepts objects and JSON strings (as returned by MapLibre clicks)", () => {
    expect(parseDetails({ a: 1 })).toEqual({ a: 1 });
    expect(parseDetails('{"a":1}')).toEqual({ a: 1 });
  });

  it("returns an empty object for anything else", () => {
    expect(parseDetails(undefined)).toEqual({});
    expect(parseDetails("")).toEqual({});
    expect(parseDetails("not json")).toEqual({});
    expect(parseDetails("42")).toEqual({});
  });
});

describe("expandCompact", () => {
  it("recognises the oldtidskort-v2 format", () => {
    expect(isCompactPayload(payload)).toBe(true);
    expect(isCompactPayload({ format: "oldtidskort-v1", features: [] })).toBe(false);
    expect(isCompactPayload(null)).toBe(false);
  });

  it("expands every row of the fixture", () => {
    const collection = expandCompact(payload);
    expect(collection.type).toBe("FeatureCollection");
    expect(collection.features).toHaveLength(payload.features.length);
  });

  it("keeps only the requested site type", () => {
    const { features } = expandCompact(payload, "gravhoej");
    expect(features).toHaveLength(6);
    expect(new Set(features.map((f) => f.properties.site_type))).toEqual(new Set(["gravhoej"]));
  });
});
