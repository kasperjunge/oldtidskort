<script lang="ts">
  import { CONFIDENCE_OPTIONS, LOCATION_OPTIONS, PROTECTION_OPTIONS } from "../data/constants";
  import type { AppState } from "../state/app.svelte";
  import LayerPanel from "./LayerPanel.svelte";
  import SelectField from "./SelectField.svelte";

  let { app }: { app: AppState } = $props();

  const suffixChoices = $derived([
    ["all", "Alle bynavne"] as const,
    ["dated", "Kun daterede endelser"] as const,
    ...app.suffixOptions,
  ]);
</script>

<div class="layers" aria-label="Datalag">
  <LayerPanel {app} key="gravhoeje">
    <SelectField
      id="protection"
      label="Fredningsstatus"
      options={PROTECTION_OPTIONS}
      bind:value={app.filters.gravhoeje.protection}
    />
  </LayerPanel>

  <LayerPanel {app} key="runesten">
    <SelectField
      id="runestone-location"
      label="Stedvurdering"
      options={LOCATION_OPTIONS}
      bind:value={app.filters.runesten.location}
    />
  </LayerPanel>

  <LayerPanel {app} key="bynavne">
    <SelectField
      id="suffix"
      label="Navneendelse"
      options={suffixChoices}
      bind:value={app.filters.bynavne.suffix}
    />
    <SelectField
      id="suffix-confidence"
      label="Sikkerhed"
      options={CONFIDENCE_OPTIONS}
      bind:value={app.filters.bynavne.confidence}
    />
    <p class="layer-note">
      Endelsen daterer <em>navnetypen</em> — ikke nødvendigvis bebyggelsen.
    </p>
  </LayerPanel>

  <LayerPanel {app} key="kirker">
    <p class="layer-note">
      Kirker og kapeller fra OpenStreetMap. Mange mangler datering; de vises under ukendt /
      udateret.
    </p>
  </LayerPanel>
</div>
