<script lang="ts">
  import Contribute from "./lib/components/Contribute.svelte";
  import CountCard from "./lib/components/CountCard.svelte";
  import Layers from "./lib/components/Layers.svelte";
  import MapView from "./lib/components/MapView.svelte";
  import SourceCredits from "./lib/components/SourceCredits.svelte";
  import SourceTabs from "./lib/components/SourceTabs.svelte";
  import { AppState } from "./lib/state/app.svelte";

  const app = new AppState();
</script>

<main>
  <SourceTabs {app} />
  <aside class="panel">
    <header>
      <div class="eyebrow"><span></span> Danmarks oldtid</div>
      <h1>Oldtiden<br />i landskabet</h1>
      <p>
        Udforsk sporene i landskabet. Vælg en datakilde øverst, og læg flere lag oven på hinanden.
      </p>
    </header>

    <CountCard {app} />
    <Layers {app} />

    <p class="layer-note">
      Fanerne skifter filtre. Aktive lag bliver på kortet, indtil du slår dem fra.
    </p>

    <Contribute />
    <SourceCredits />
  </aside>
  <MapView {app} />
</main>
