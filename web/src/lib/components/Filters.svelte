<script lang="ts">
  import { PROTECTION_OPTIONS } from "../data/constants";
  import type { AppState } from "../state/app.svelte";
  import SelectField from "./SelectField.svelte";

  let { app }: { app: AppState } = $props();
</script>

<section class="filters" aria-labelledby="filters-title">
  <h2 id="filters-title">Filtre</h2>
  <SelectField
    id="period"
    label="Periode"
    options={app.periodOptions}
    bind:value={app.filters.period}
  />
  <SelectField
    id="protection"
    label="Fredningsstatus"
    options={PROTECTION_OPTIONS}
    bind:value={app.filters.protection}
  />
  {#if app.activeFilters > 0}
    <button type="button" class="reset" id="reset-filters" onclick={() => app.resetFilters()}>
      Nulstil filtre
    </button>
  {/if}
</section>
