<script lang="ts">
  import { formatNumber } from "../data/format";
  import type { AppState } from "../state/app.svelte";
  import Contribute from "./Contribute.svelte";
  import Filters from "./Filters.svelte";
  import Legend from "./Legend.svelte";
  import SourceCredits from "./SourceCredits.svelte";

  let { app }: { app: AppState } = $props();

  const visible = $derived(app.ready ? formatNumber(app.visibleCount) : "—");
</script>

<!-- A sidebar on wide screens; a bottom sheet with a summary bar on small screens. -->
<aside class={["panel", { open: app.sheetOpen }]}>
  <button
    type="button"
    class="sheet-bar"
    id="sheet-toggle"
    aria-expanded={app.sheetOpen}
    aria-controls="panel-body"
    onclick={() => app.toggleSheet()}
  >
    <span class="grip" aria-hidden="true"></span>
    <span class="sheet-summary">
      <strong id="sheet-count">{visible}</strong>
      <span>gravhøje i kortudsnittet</span>
    </span>
    <span class="sheet-action">
      {app.sheetOpen ? "Luk" : "Filtre"}
      {#if app.activeFilters > 0 && !app.sheetOpen}<span class="badge">
          {app.activeFilters}
        </span>{/if}
    </span>
  </button>

  <div class="panel-body" id="panel-body">
    <header>
      <div class="eyebrow"><span></span> Danmarks oldtid</div>
      <h1>Oldtiden <br />i landskabet</h1>
      <p>
        Næsten 100.000 registrerede gravhøje fra hele Danmark. Zoom ind på dit lokalområde, filtrér
        efter periode og fredning, og tryk på en høj for at se registreringen.
      </p>
    </header>

    <section class="count-card" aria-live="polite">
      <strong id="visible-count">{visible}</strong>
      <span>gravhøje i kortudsnittet</span>
      <small id="total-count">
        {app.ready
          ? `${formatNumber(app.features.length)} registrerede gravhøje i hele Danmark`
          : "Indlæser det landsdækkende arkiv …"}
      </small>
    </section>

    <Filters {app} />
    <Legend />
    <Contribute />
    <SourceCredits />
  </div>
</aside>
