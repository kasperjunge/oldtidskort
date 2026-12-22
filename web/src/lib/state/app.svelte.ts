import { LAYER_KEYS, type LayerKey } from "../data/constants";
import { suffixOptions } from "../data/expand";
import type { DescribableProperties } from "../data/format";
import type { SiteFeature } from "../data/types";
import {
  countInBounds,
  defaultFilters,
  filterLayer,
  groupByLayer,
  type Bounds,
  type FilterState,
} from "../filters/filters";

export type LoadStatus = "loading" | "ready" | "error";

/** All UI state. Tab focus and layer visibility are independent. */
export class AppState {
  status = $state<LoadStatus>("loading");
  selectedTab = $state<LayerKey>("gravhoeje");
  filters = $state<FilterState>(defaultFilters());
  /** Site shown in the detail panel, or null when it is closed. */
  detail = $state.raw<DescribableProperties | null>(null);
  /** Current map viewport; counts only consider sites inside it. */
  bounds = $state.raw<Bounds | null>(null);

  /**
   * 100k+ features: kept raw (not deeply reactive) so Svelte never proxies them.
   * Replaced wholesale once when data has loaded.
   */
  features = $state.raw<SiteFeature[]>([]);

  readonly byLayer = $derived(groupByLayer(this.features));
  readonly suffixOptions = $derived(suffixOptions(this.byLayer.bynavne));

  // One derived per layer, so changing one layer's filters only refilters
  // (and re-uploads to the map) that layer.
  readonly #gravhoeje = $derived(filterLayer("gravhoeje", this.byLayer.gravhoeje, this.filters));
  readonly #runesten = $derived(filterLayer("runesten", this.byLayer.runesten, this.filters));
  readonly #bynavne = $derived(filterLayer("bynavne", this.byLayer.bynavne, this.filters));
  readonly #kirker = $derived(filterLayer("kirker", this.byLayer.kirker, this.filters));

  /** The sites a layer draws (empty when switched off). */
  matching(key: LayerKey): SiteFeature[] {
    switch (key) {
      case "gravhoeje":
        return this.#gravhoeje;
      case "runesten":
        return this.#runesten;
      case "bynavne":
        return this.#bynavne;
      case "kirker":
        return this.#kirker;
    }
  }

  /** Matching sites inside the current viewport, per layer. */
  readonly counts = $derived(
    Object.fromEntries(
      LAYER_KEYS.map((key) => [key, countInBounds(this.matching(key), this.bounds)]),
    ) as Record<LayerKey, number>,
  );

  readonly visibleTotal = $derived(LAYER_KEYS.reduce((sum, key) => sum + this.counts[key], 0));

  readonly ready = $derived(this.status === "ready");
}
