import type { StyleSpecification } from "maplibre-gl";

/** Initial view on wide screens: all of Denmark. */
export const INITIAL_VIEW = { center: [10.3, 56.15] as [number, number], zoom: 6.25 };
/** Mainland Denmark and the main islands (Bornholm excluded); fitted on narrow screens. */
export const DENMARK_BOUNDS: [[number, number], [number, number]] = [
  [8.05, 54.55],
  [12.7, 57.76],
];
export const ZOOM_RANGE = { minZoom: 5.5, maxZoom: 17 };

/** Desaturated OpenStreetMap raster base so the data layers stand out. */
export const BASE_STYLE: StyleSpecification = {
  version: 8,
  glyphs: "https://fonts.openmaptiles.org/{fontstack}/{range}.pbf",
  sources: {
    base: {
      type: "raster",
      tiles: ["https://tile.openstreetmap.org/{z}/{x}/{y}.png"],
      tileSize: 256,
      attribution: "© OpenStreetMap-bidragsydere",
    },
  },
  layers: [
    {
      id: "base",
      type: "raster",
      source: "base",
      paint: {
        "raster-saturation": -0.86,
        "raster-contrast": -0.08,
        "raster-brightness-min": 0.18,
        "raster-brightness-max": 0.95,
        "raster-opacity": 0.72,
      },
    },
  ],
};
