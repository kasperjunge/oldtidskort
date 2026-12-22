<script lang="ts">
  import { LAYER_KEYS, LAYERS, type LayerKey } from "../data/constants";
  import type { AppState } from "../state/app.svelte";
  import LegendDot from "./LegendDot.svelte";

  let { app }: { app: AppState } = $props();

  const buttons: Partial<Record<LayerKey, HTMLButtonElement>> = {};

  /** Arrow keys, Home and End move between tabs (WAI-ARIA tabs pattern). */
  function onKeydown(event: KeyboardEvent, index: number) {
    const count = LAYER_KEYS.length;
    const next = (
      {
        ArrowRight: (index + 1) % count,
        ArrowLeft: (index + count - 1) % count,
        Home: 0,
        End: count - 1,
      } as Record<string, number>
    )[event.key];
    if (next === undefined) return;
    event.preventDefault();
    const key = LAYER_KEYS[next];
    app.selectedTab = key;
    buttons[key]?.focus();
  }
</script>

<div class="source-tabs" role="tablist" aria-label="Datakilder">
  {#each LAYER_KEYS as key, index (key)}
    <button
      bind:this={buttons[key]}
      type="button"
      role="tab"
      id="tab-{key}"
      class={{ enabled: app.filters[key].enabled }}
      aria-controls="panel-{key}"
      aria-selected={app.selectedTab === key}
      tabindex={app.selectedTab === key ? 0 : -1}
      onclick={() => (app.selectedTab = key)}
      onkeydown={(event) => onKeydown(event, index)}
    >
      <LegendDot kind={LAYERS[key].legend} />{LAYERS[key].label}<span class="tab-status">
        {app.filters[key].enabled ? "Til" : "Fra"}
      </span>
    </button>
  {/each}
</div>
