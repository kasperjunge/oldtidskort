<script lang="ts">
  import MapView from "./lib/components/MapView.svelte";
  import Panel from "./lib/components/Panel.svelte";
  import { AppState } from "./lib/state/app.svelte";

  const app = new AppState();

  function onKeydown(event: KeyboardEvent) {
    if (event.key !== "Escape") return;
    if (app.detail) app.closeDetail();
    else if (app.sheetOpen) app.sheetOpen = false;
  }
</script>

<svelte:window onkeydown={onKeydown} />

<main>
  <Panel {app} />
  <MapView {app} />
</main>
