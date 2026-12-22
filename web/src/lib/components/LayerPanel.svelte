<script lang="ts">
  import type { Snippet } from "svelte";
  import { LAYERS, PERIOD_OPTIONS, type LayerKey } from "../data/constants";
  import { formatNumber } from "../data/format";
  import type { AppState } from "../state/app.svelte";
  import LegendDot from "./LegendDot.svelte";
  import SelectField from "./SelectField.svelte";

  interface Props {
    app: AppState;
    key: LayerKey;
    /** Layer-specific filters, rendered below the period select. */
    children?: Snippet;
  }

  let { app, key, children }: Props = $props();

  const layer = $derived(LAYERS[key]);
  const toggleLabel = $derived(`Vis ${layer.label.toLowerCase()} på kortet`);
</script>

<!-- Every panel stays mounted, so filter choices survive tab switches. -->
<div
  class="layer"
  data-layer={key}
  id="panel-{key}"
  role="tabpanel"
  aria-labelledby="tab-{key}"
  hidden={app.selectedTab !== key}
>
  <h2>{layer.label}</h2>
  <label class="layer-head">
    <input
      type="checkbox"
      id="layer-{key}"
      aria-label={toggleLabel}
      bind:checked={app.filters[key].enabled}
    />
    {#if layer.panelLegend}<LegendDot kind={layer.legend} />{/if}
    <span class="layer-name">{toggleLabel}</span>
    <span class="layer-count" id="count-{key}">
      {app.ready ? formatNumber(app.counts[key]) : "—"}
    </span>
  </label>
  <div class="layer-body">
    <SelectField
      id="period-{key}"
      label="Periode"
      options={PERIOD_OPTIONS}
      bind:value={app.filters[key].period}
    />
    {@render children?.()}
  </div>
</div>
