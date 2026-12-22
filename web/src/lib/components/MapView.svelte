<script lang="ts">
  import maplibregl from "maplibre-gl";
  import { onMount } from "svelte";
  import type { DescribableProperties } from "../data/format";
  import { loadSites } from "../data/load";
  import type { Bounds } from "../filters/filters";
  import { addMoundLayer, MOUND_LAYER, setMoundData } from "../map/layers";
  import { addSelectionLayer, setSelection } from "../map/selection";
  import { BASE_STYLE, DENMARK_BOUNDS, INITIAL_VIEW, ZOOM_RANGE } from "../map/style";
  import { isNarrow } from "../state/media";
  import type { AppState } from "../state/app.svelte";
  import DetailPanel from "./DetailPanel.svelte";

  let { app }: { app: AppState } = $props();

  /** Tap tolerance in pixels: small mounds must be easy to hit with a finger. */
  const HIT_RADIUS = 14;

  let container: HTMLDivElement;
  let map: maplibregl.Map | undefined;
  let layersReady = $state(false);

  function viewport(target: maplibregl.Map): Bounds {
    const bounds = target.getBounds();
    return {
      west: bounds.getWest(),
      south: bounds.getSouth(),
      east: bounds.getEast(),
      north: bounds.getNorth(),
    };
  }

  /** The rendered mound nearest to a point within HIT_RADIUS, if any. */
  function moundAt(target: maplibregl.Map, point: maplibregl.Point) {
    const box: [maplibregl.PointLike, maplibregl.PointLike] = [
      [point.x - HIT_RADIUS, point.y - HIT_RADIUS],
      [point.x + HIT_RADIUS, point.y + HIT_RADIUS],
    ];
    let best: { feature: maplibregl.MapGeoJSONFeature; distance: number } | undefined;
    for (const feature of target.queryRenderedFeatures(box, { layers: [MOUND_LAYER] })) {
      if (feature.geometry.type !== "Point") continue;
      const projected = target.project(feature.geometry.coordinates as [number, number]);
      const distance = projected.dist(point);
      if (!best || distance < best.distance) best = { feature, distance };
    }
    return best?.feature;
  }

  $effect(() => {
    const features = app.matching;
    if (layersReady && map) setMoundData(map, features);
  });

  $effect(() => {
    const point = app.selectedPoint;
    if (layersReady && map) setSelection(map, point);
  });

  onMount(() => {
    const narrow = isNarrow();
    const instance = new maplibregl.Map({
      container,
      style: BASE_STYLE,
      ...(narrow ? { bounds: DENMARK_BOUNDS, fitBoundsOptions: { padding: 12 } } : INITIAL_VIEW),
      ...ZOOM_RANGE,
      // Rotating and tilting a flat point map only gets in the way, especially on touch.
      dragRotate: false,
      pitchWithRotate: false,
      touchPitch: false,
      attributionControl: { compact: true },
    });
    instance.touchZoomRotate.disableRotation();
    instance.keyboard.disableRotation();
    map = instance;
    instance.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");
    instance.addControl(
      new maplibregl.GeolocateControl({
        positionOptions: { enableHighAccuracy: true },
        fitBoundsOptions: { maxZoom: 13 },
        trackUserLocation: true,
      }),
      "top-right",
    );

    // Start downloading while the map initialises; errors are handled on load.
    const sites = loadSites();
    sites.catch(() => {});

    instance.on("load", async () => {
      try {
        const data = await sites;
        addMoundLayer(instance);
        addSelectionLayer(instance);
        instance.on("click", (event) => {
          const feature = moundAt(instance, event.point);
          if (!feature) {
            app.closeDetail();
            return;
          }
          const [lon, lat] = (feature.geometry as { coordinates: number[] }).coordinates;
          const coordinates: [number, number] = [lon, lat];
          app.openDetail(feature.properties as DescribableProperties, coordinates);
          // Keep the tapped mound visible above the detail sheet on small screens.
          if (isNarrow() && event.point.y > container.clientHeight * 0.4) {
            instance.easeTo({
              center: coordinates,
              offset: [0, -container.clientHeight * 0.22],
              duration: 300,
            });
          }
        });
        instance.on("mousemove", (event) => {
          instance.getCanvas().style.cursor = moundAt(instance, event.point) ? "pointer" : "";
        });
        app.features = data.features;
        app.bounds = viewport(instance);
        layersReady = true;
        app.status = "ready";
      } catch (error) {
        app.status = "error";
        console.error(error);
      }
    });

    // Panning only changes the count, never which features are drawn.
    instance.on("moveend", () => {
      app.bounds = viewport(instance);
    });

    return () => {
      instance.remove();
      map = undefined;
    };
  });
</script>

<section class="map-wrap" aria-label="Kort over danske gravhøje">
  <div id="map" bind:this={container}></div>
  {#if app.status === "loading"}
    <div id="loading" class="loading"><i></i><span>Henter gravhøjene</span></div>
  {:else if app.status === "error"}
    <div id="error" class="error" role="alert">
      <strong>Kortdata kunne ikke indlæses</strong>
      <span>
        Kør <code>make data</code> og derefter <code>make dev</code> for at bygge data og åbne kortet
        korrekt.
      </span>
    </div>
  {/if}
  <DetailPanel {app} />
</section>
