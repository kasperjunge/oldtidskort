import { describe, expect, it } from "vitest";
import { describeSite, displayValue, formatNumber } from "./format";

describe("formatNumber", () => {
  it("uses Danish grouping", () => {
    expect(formatNumber(123456)).toBe("123.456");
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

  it("parses stringified details from map clicks and shows name, link and municipality", () => {
    const view = describeSite({
      site_type: "gravhoej",
      name: "Kongehøj",
      description: "Rundhøj",
      period: "ukendt",
      period_raw: "Oldtid",
      url: "http://www.kulturarv.dk/fundogfortidsminder/Lokalitet/23",
      municipality: "Silkeborg",
      protected: false,
      extra: JSON.stringify({ anlaegsbetegnelse: "Langhøj", stednr: null }),
    });
    expect(view.tag).toBe("Oldtid / ukendt");
    expect(view.title).toBe("Kongehøj");
    expect(view.rows).toEqual([
      ["Type", "Langhøj"],
      ["Datering", "Oldtid"],
      ["Status", "Ikke fredet"],
      ["Stednr.", null],
      ["Kommune", "Silkeborg"],
    ]);
    expect(view.linkHref).toBe("http://www.kulturarv.dk/fundogfortidsminder/Lokalitet/23");
  });

  it("falls back to the description and an unknown period", () => {
    const view = describeSite({ site_type: "gravhoej", description: "Dysse", extra: null });
    expect(view.title).toBe("Dysse");
    expect(view.tag).toBe("Ukendt periode");
  });
});
