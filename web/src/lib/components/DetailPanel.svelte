<script lang="ts">
  import { describeSite, displayValue } from "../data/format";
  import type { AppState } from "../state/app.svelte";

  let { app }: { app: AppState } = $props();

  const view = $derived(app.detail ? describeSite(app.detail) : null);
</script>

{#if view}
  <article id="detail" class="detail" aria-labelledby="detail-title">
    <button
      type="button"
      id="detail-close"
      aria-label="Luk detaljer"
      onclick={() => app.closeDetail()}
    >
      ×
    </button>
    <span id="detail-period" class="tag">{view.tag}</span>
    <h2 id="detail-title">{view.title}</h2>
    <dl id="detail-fields">
      {#each view.rows as [label, value], index (index)}
        <dt>{label}</dt>
        <dd>{displayValue(value)}</dd>
      {/each}
    </dl>
    <a id="detail-link" href={view.linkHref} target="_blank" rel="noreferrer">{view.linkText}</a>
  </article>
{/if}
