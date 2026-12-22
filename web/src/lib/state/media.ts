/** Breakpoint below which the panel becomes a bottom sheet (keep in sync with app.css). */
export const NARROW_QUERY = "(max-width: 720px)";

export function isNarrow(): boolean {
  return typeof window !== "undefined" && window.matchMedia(NARROW_QUERY).matches;
}
