import type { GeoJSONSource, Map as MapLibreMap } from "maplibre-gl";

const SOURCE_ID = "selected";

/** A ring around the site shown in the detail panel, drawn above the mounds. */
export function addSelectionLayer(map: MapLibreMap): void {
  map.addSource(SOURCE_ID, { type: "geojson", data: { type: "FeatureCollection", features: [] } });
  map.addLayer({
    id: "selected-ring",
    type: "circle",
    source: SOURCE_ID,
    paint: {
      "circle-radius": ["interpolate", ["linear"], ["zoom"], 5.5, 7, 12, 11, 16, 14],
      "circle-color": "rgba(0, 0, 0, 0)",
      "circle-stroke-color": "#22302a",
      "circle-stroke-width": 2.5,
    },
  });
}

export function setSelection(map: MapLibreMap, point: [number, number] | null): void {
  map.getSource<GeoJSONSource>(SOURCE_ID)?.setData({
    type: "FeatureCollection",
    features: point
      ? [{ type: "Feature", properties: {}, geometry: { type: "Point", coordinates: point } }]
      : [],
  });
}
