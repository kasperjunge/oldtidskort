<script lang="ts">
  import type { LayerDefinition } from "../data/constants";

  let { kind }: { kind: LayerDefinition["legend"] } = $props();
</script>

<span class="legend-dot {kind}"></span>
