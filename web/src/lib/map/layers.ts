import type { ExpressionSpecification, GeoJSONSource, Map as MapLibreMap } from "maplibre-gl";
import { LAYER_KEYS, PERIOD_COLORS, type LayerKey } from "../data/constants";
import type { SiteFeature } from "../data/types";

const RUNESTONE_COLOR = "#315d69";

const periodColor: ExpressionSpecification = [
  "match",
  ["get", "period"],
  ...(Object.entries(PERIOD_COLORS).flat() as [string, string]),
  PERIOD_COLORS.ukendt,
] as unknown as ExpressionSpecification;

/** Draws the runestone diamond: outlined (historical location) or filled (current location). */
function addRunestoneIcon(map: MapLibreMap, name: string, filled: boolean): void {
  const size = 32;
  const canvas = document.createElement("canvas");
  canvas.width = size;
  canvas.height = size;
  const context = canvas.getContext("2d");
  if (!context) return;
  context.translate(size / 2, size / 2);
  context.rotate(Math.PI / 4);
  context.fillStyle = filled ? RUNESTONE_COLOR : "#f8f5ed";
  context.strokeStyle = RUNESTONE_COLOR;
  context.lineWidth = 3;
  context.fillRect(-7, -7, 14, 14);
  context.strokeRect(-7, -7, 14, 14);
  map.addImage(name, context.getImageData(0, 0, size, size), { pixelRatio: 2 });
}

/**
 * One GeoJSON source per data layer (named by layer key) and the MapLibre
 * layers drawn from them. Stacking, bottom to top: placename dots, mounds,
 * placename labels, runestones, churches.
 */
export function addSiteLayers(map: MapLibreMap): void {
  for (const key of LAYER_KEYS) {
    map.addSource(key, { type: "geojson", data: { type: "FeatureCollection", features: [] } });
  }

  map.addLayer({
    id: "mounds",
    type: "circle",
    source: "gravhoeje",
    paint: {
      "circle-color": ["case", ["get", "protected"], "#9c563e", "#b89466"],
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

  // Placenames sit below the finds: they are context, not registrations.
  map.addLayer(
    {
      id: "placename-dots",
      type: "circle",
      source: "bynavne",
      paint: {
        "circle-color": periodColor,
        "circle-radius": ["interpolate", ["linear"], ["zoom"], 5.5, 1.6, 9, 2.6, 13, 4],
        "circle-opacity": 0.85,
        "circle-stroke-width": 1,
        "circle-stroke-color": "#f8f5ed",
      },
    },
    "mounds",
  );

  map.addLayer({
    id: "placename-labels",
    type: "symbol",
    source: "bynavne",
    minzoom: 8,
    layout: {
      "text-field": ["get", "name"],
      "text-font": ["Noto Sans Regular"],
      "text-size": ["interpolate", ["linear"], ["zoom"], 8, 10, 13, 13],
      "text-offset": [0, 0.9],
      "text-anchor": "top",
      "text-padding": 4,
    },
    paint: { "text-color": periodColor, "text-halo-color": "#f8f5ed", "text-halo-width": 1.4 },
  });

  addRunestoneIcon(map, "runestone-history", false);
  addRunestoneIcon(map, "runestone-current", true);
  map.addLayer({
    id: "runestones",
    type: "symbol",
    source: "runesten",
    layout: {
      "icon-image": [
        "case",
        ["==", ["get", "location_role"], "current_location"],
        "runestone-current",
        "runestone-history",
      ],
      "icon-allow-overlap": true,
      "icon-size": ["interpolate", ["linear"], ["zoom"], 5.5, 0.55, 9, 0.75, 13, 1],
    },
  });

  map.addLayer({
    id: "churches",
    type: "circle",
    source: "kirker",
    paint: {
      "circle-color": "#75608a",
      "circle-stroke-color": "#faf8f2",
      "circle-stroke-width": 1.5,
      "circle-radius": ["interpolate", ["linear"], ["zoom"], 5.5, 2.5, 10, 4, 15, 7],
    },
  });
}

export function setLayerData(map: MapLibreMap, key: LayerKey, features: SiteFeature[]): void {
  const source = map.getSource<GeoJSONSource>(key);
  // MapLibre only reads the features; the cast avoids copying 100k objects.
  source?.setData({ type: "FeatureCollection", features } as unknown as Parameters<
    GeoJSONSource["setData"]
  >[0]);
}
