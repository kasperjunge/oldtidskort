import type { GeoJSONSource, Map as MapLibreMap } from "maplibre-gl";
import { MOUND_COLORS } from "../data/constants";
import type { SiteFeature } from "../data/types";

export const SOURCE_ID = "gravhoeje";
export const MOUND_LAYER = "mounds";

/** The burial mound source and the circle layer drawn from it. */
export function addMoundLayer(map: MapLibreMap): void {
  map.addSource(SOURCE_ID, { type: "geojson", data: { type: "FeatureCollection", features: [] } });
  map.addLayer({
    id: MOUND_LAYER,
    type: "circle",
    source: SOURCE_ID,
    paint: {
      "circle-color": [
        "case",
        ["get", "protected"],
        MOUND_COLORS.protected,
        MOUND_COLORS.unprotected,
      ],
      "circle-radius": [
        "interpolate",
        ["linear"],
        ["zoom"],
        5.5,
        0.7,
        7,
        1,
        9,
        1.8,
        12,
        4.5,
        16,
        7,
      ],
      "circle-opacity": ["interpolate", ["linear"], ["zoom"], 5.5, 0.52, 8, 0.68, 12, 0.88],
      "circle-stroke-width": ["interpolate", ["linear"], ["zoom"], 8, 0, 12, 1],
      "circle-stroke-color": "#fff4e6",
    },
  });
}

export function setMoundData(map: MapLibreMap, features: SiteFeature[]): void {
  const source = map.getSource<GeoJSONSource>(SOURCE_ID);
  // MapLibre only reads the features; the cast avoids copying 100k objects.
  source?.setData({ type: "FeatureCollection", features } as unknown as Parameters<
    GeoJSONSource["setData"]
  >[0]);
}
