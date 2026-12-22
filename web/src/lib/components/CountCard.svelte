<script lang="ts">
  import { formatNumber } from "../data/format";
  import type { AppState } from "../state/app.svelte";

  let { app }: { app: AppState } = $props();
</script>

<section class="count-card" aria-live="polite">
  <strong id="visible-count">{app.ready ? formatNumber(app.visibleTotal) : "—"}</strong>
  <span>punkter i kortudsnittet</span>
  <small id="total-count">
    {app.ready
      ? `${formatNumber(app.features.length)} registreringer i hele Danmark`
      : "Indlæser det landsdækkende arkiv …"}
  </small>
</section>
