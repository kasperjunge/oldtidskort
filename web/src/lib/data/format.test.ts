import { describe, expect, it } from "vitest";
import { describeSite, displayValue, formatNumber, formatYears } from "./format";

describe("formatNumber", () => {
  it("uses Danish grouping", () => {
    expect(formatNumber(123456)).toBe("123.456");
  });
});

describe("formatYears", () => {
  it("formats open and closed ranges", () => {
    expect(formatYears(200, 800)).toBe("ca. 200–800 e.Kr.");
    expect(formatYears(null, 800)).toBe("ca. ?–800 e.Kr.");
    expect(formatYears(undefined, undefined)).toBeNull();
  });
});

describe("displayValue", () => {
  it("falls back to 'Ikke angivet'", () => {
    expect(displayValue(null)).toBe("Ikke angivet");
    expect(displayValue("")).toBe("Ikke angivet");
    expect(displayValue("x")).toBe("x");
  });
});

describe("describeSite", () => {
  it("describes a burial mound", () => {
    const view = describeSite({
      site_type: "gravhoej",
      name: null,
      period: "bronzealder",
      period_raw: "Bronzealder",
      url: null,
      protected: true,
      extra: { anlaegsbetegnelse: "Rundhøj", stednr: "1-2" },
    });
    expect(view.tag).toBe("Bronzealder");
    expect(view.title).toBe("Rundhøj");
    expect(view.rows).toEqual([
      ["Type", "Rundhøj"],
      ["Datering", "Bronzealder"],
      ["Status", "Fredet"],
      ["Stednr.", "1-2"],
    ]);
    expect(view.linkText).toBe("Se i Fund og Fortidsminder ↗");
    expect(view.linkHref).toBe("https://www.kulturarv.dk/fundogfortidsminder/");
  });

  it("describes a runestone, parsing stringified details", () => {
    const view = describeSite({
      site_type: "runesten",
      name: "Jellingstenen",
      period: "vikingetid",
      url: "https://www.wikidata.org/wiki/Q1",
      extra: JSON.stringify({
        katalognummer: "DR 41",
        location_role: "current_location",
        review_status: "reviewed",
        uncertainty_m: 1500,
      }),
    });
    expect(view.title).toBe("Jellingstenen");
    expect(view.tag).toBe("Vikingetid");
    expect(view.linkHref).toBe("https://www.wikidata.org/wiki/Q1");
    expect(view.linkText).toBe("Se posten på Wikidata ↗");
    expect(view.rows).toContainEqual(["Stedtype", "Nuværende placering"]);
    expect(view.rows).toContainEqual(["Datastatus", "Kilderolle kontrolleret"]);
    expect(view.rows).toContainEqual(["Usikkerhed", "ca. 1.500 m"]);
  });

  it("describes dated and undated placenames", () => {
    const dated = describeSite({
      site_type: "bynavn",
      name: "Odense",
      period: "jernalder",
      extra: {
        suffix: "vi",
        suffix_label: "-vi / -ve",
        confidence: "high",
        place_rank: "city",
        population: 180000,
      },
    });
    expect(dated.tag).toBe("Jernalder");
    expect(dated.rows).toContainEqual(["Endelse", "-vi / -ve (-vi)"]);
    expect(dated.rows).toContainEqual(["Navnelag", "Jernalder"]);
    expect(dated.rows).toContainEqual(["Sikkerhed", "Veletableret navnelag"]);
    expect(dated.rows).toContainEqual(["Bebyggelse", "By"]);
    expect(dated.rows).toContainEqual(["Indbyggere", "180.000"]);

    const undated = describeSite({
      site_type: "bynavn",
      name: "Nyhavn",
      period: "ukendt",
      extra: {},
    });
    expect(undated.tag).toBe("Udateret navn");
    expect(undated.rows[0]).toEqual(["Endelse", "Ingen dateret endelse"]);
    expect(undated.linkText).toBe("Se stedet i OpenStreetMap ↗");
  });

  it("describes a church and falls back to the type name", () => {
    const view = describeSite({
      site_type: "kirke",
      name: null,
      period: "ukendt",
      period_raw: "1852",
    });
    expect(view.title).toBe("Kirke");
    expect(view.tag).toBe("Oldtid / ukendt");
    expect(view.rows[0]).toEqual(["Type", "Kirke / kapel"]);
    expect(view.linkText).toBe("Se kilden ↗");
  });

  it("uses the raw period when the key is unknown", () => {
    const view = describeSite({ site_type: "kirke", period: "andet", period_raw: "C12" });
    expect(view.tag).toBe("C12");
  });
});
