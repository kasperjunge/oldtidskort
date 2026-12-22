<script lang="ts">
  import maplibregl from "maplibre-gl";
  import { onMount } from "svelte";
  import { LAYER_KEYS, LAYERS } from "../data/constants";
  import type { DescribableProperties } from "../data/format";
  import { loadSites } from "../data/load";
  import type { Bounds } from "../filters/filters";
  import { addSiteLayers, setLayerData } from "../map/layers";
  import { BASE_STYLE, INITIAL_VIEW, ZOOM_RANGE } from "../map/style";
  import type { AppState } from "../state/app.svelte";
  import DetailPanel from "./DetailPanel.svelte";

  let { app }: { app: AppState } = $props();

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

  // One effect per layer: changing one layer's filters only re-uploads that layer.
  for (const key of LAYER_KEYS) {
    $effect(() => {
      const features = app.matching(key);
      if (layersReady && map) setLayerData(map, key, features);
    });
  }

  onMount(() => {
    const instance = new maplibregl.Map({
      container,
      style: BASE_STYLE,
      ...INITIAL_VIEW,
      ...ZOOM_RANGE,
    });
    map = instance;
    instance.addControl(new maplibregl.NavigationControl({ showCompass: false }), "top-right");

    // Start downloading while the map initialises; errors are handled on load.
    const sites = loadSites();
    sites.catch(() => {});

    instance.on("load", async () => {
      try {
        const data = await sites;
        addSiteLayers(instance);
        const siteLayers = LAYER_KEYS.flatMap((key) => LAYERS[key].mapLayers);
        // One click handler for all site layers: the topmost rendered feature
        // wins, so overlapping sites open the one drawn on top.
        instance.on("click", (event) => {
          const [feature] = instance.queryRenderedFeatures(event.point, { layers: siteLayers });
          if (feature) app.detail = feature.properties as DescribableProperties;
        });
        for (const layerId of siteLayers) {
          instance.on("mouseenter", layerId, () => {
            instance.getCanvas().style.cursor = "pointer";
          });
          instance.on("mouseleave", layerId, () => {
            instance.getCanvas().style.cursor = "";
          });
        }
        app.features = data.features;
        app.bounds = viewport(instance);
        layersReady = true;
        app.status = "ready";
      } catch (error) {
        app.status = "error";
        console.error(error);
      }
    });

    // Panning only changes the counts, never which features are drawn.
    instance.on("moveend", () => {
      app.bounds = viewport(instance);
    });

    return () => {
      instance.remove();
      map = undefined;
    };
  });
</script>

<section class="map-wrap" aria-label="Kort over danske gravhøje, runesten, kirker og bynavne">
  <div id="map" bind:this={container}></div>
  {#if app.status === "loading"}
    <div id="loading" class="loading"><i></i><span>Henter kortets lokaliteter</span></div>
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
