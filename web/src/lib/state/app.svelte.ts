import type { DescribableProperties } from "../data/format";
import type { SiteFeature } from "../data/types";
import {
  activeFilterCount,
  countInBounds,
  defaultFilters,
  filterMounds,
  periodOptions,
  type Bounds,
  type MoundFilters,
} from "../filters/filters";

export type LoadStatus = "loading" | "ready" | "error";

/** All UI state. */
export class AppState {
  status = $state<LoadStatus>("loading");
  filters = $state<MoundFilters>(defaultFilters());
  /** Site shown in the detail panel, or null when it is closed. */
  detail = $state.raw<DescribableProperties | null>(null);
  /** Position of the site in the detail panel, highlighted on the map. */
  selectedPoint = $state.raw<[number, number] | null>(null);
  /** Current map viewport; the count only considers sites inside it. */
  bounds = $state.raw<Bounds | null>(null);
  /** Whether the bottom sheet is expanded (small screens only; desktop always shows the panel). */
  sheetOpen = $state(false);

  /**
   * ~100k features: kept raw (not deeply reactive) so Svelte never proxies them.
   * Replaced wholesale once when data has loaded.
   */
  features = $state.raw<SiteFeature[]>([]);

  readonly matching = $derived(filterMounds(this.features, this.filters));
  readonly visibleCount = $derived(countInBounds(this.matching, this.bounds));
  readonly periodOptions = $derived(periodOptions(this.features));
  readonly activeFilters = $derived(activeFilterCount(this.filters));
  readonly ready = $derived(this.status === "ready");

  openDetail(properties: DescribableProperties, point: [number, number]): void {
    this.detail = properties;
    this.selectedPoint = point;
    this.sheetOpen = false;
  }

  closeDetail(): void {
    this.detail = null;
    this.selectedPoint = null;
  }

  toggleSheet(): void {
    this.sheetOpen = !this.sheetOpen;
    if (this.sheetOpen) this.closeDetail();
  }

  resetFilters(): void {
    this.filters = defaultFilters();
  }
}
