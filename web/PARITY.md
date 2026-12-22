# Frontend parity checklist

Inventory of the original vanilla frontend (`web/index.html`, `web/app.js`,
`web/style.css` on `main`) and its status in the Svelte 5 SPA.
Verified by pixel-diffing Playwright screenshots of the old and new frontend
with the same fixture data (desktop 1440x900 and mobile 390x844, initial view,
two layers enabled, and the detail panel for every site type): all identical.

## Document head / SEO

- [x] `lang="da"`, charset, viewport
- [x] Meta description, title, canonical URL
- [x] Open Graph tags (type, locale, site_name, url, title, description, image + size + alt)
- [x] `twitter:card`
- [x] Google Fonts preconnects + DM Sans (400/500/600) and Newsreader (500/600, opsz)
- [x] JSON-LD `WebApplication` + `Dataset` block (moved from end of body into head; content unchanged)
- [x] MapLibre CSS (now bundled from npm `maplibre-gl@5.6.2` instead of unpkg)
- [x] `og.jpg` served at site root (`public/og.jpg`)
- [x] `robots.txt` and `sitemap.xml` (now static files in `public/`; sitemap has no `lastmod`)
- [x] `.nojekyll` dropped: not needed with `actions/deploy-pages` (intentional)

## Layout and styling

- [x] Grid layout: 340px side panel + map, top tab bar over the map column
- [x] `style.css` ported verbatim to `src/app.css` (same colours, typography, spacing, cascade order); unused `.filters` rules dropped (no element used them)
- [x] Mobile layout (<= 720px): tabs on top, compact panel (max 40vh), map below; extra tightening <= 420px
- [x] Legend dots per layer (mound circle, runestone diamond, placename tricolour, church circle)
- [x] Church layer row has no legend dot in the panel (as before; the tab has one)
- [x] Focus-visible outlines on buttons, selects and checkboxes

## Tabs (Gravhøje, Runesten, Bynavne, Kirker)

- [x] `role="tablist"` / `role="tab"` / `role="tabpanel"`, `aria-controls`, `aria-selected`, `aria-labelledby`, roving `tabindex`
- [x] Keyboard: ArrowLeft/ArrowRight (wrapping), Home, End move selection and focus
- [x] Only the selected tab's panel is shown; tab focus and layer visibility are independent
- [x] Tab status badge "Til"/"Fra" + `.enabled` class (green badge) reflects the layer toggle
- [x] Filter state preserved across tab switches (panels stay mounted)

## Layers and filters

- [x] Per-layer on/off checkbox with `aria-label` "Vis <lag> på kortet"; Gravhøje on by default, others off
- [x] Per-layer period select (Alle perioder, Stenalder … 1536 og senere, Ukendt / udateret)
- [x] Gravhøje: Fredningsstatus (all / protected / unprotected)
- [x] Runesten: Stedvurdering (location role)
- [x] Bynavne: Navneendelse (all / dated / every suffix family found in the data, sorted by Danish label)
- [x] Bynavne: Sikkerhed (minimum confidence rank: high > medium > low)
- [x] Layer notes (placename dating caveat, church note, "Fanerne skifter filtre …")
- [x] Disabled layer draws nothing and counts 0

## Counts

- [x] Big "punkter i kortudsnittet" count = sum of matching sites inside the viewport (`aria-live="polite"`)
- [x] Per-layer count in the layer row
- [x] "N registreringer i hele Danmark" total; "Indlæser det landsdækkende arkiv …" before load; "—" placeholders
- [x] Counts update on `moveend` only; panning never re-uploads data

## Map

- [x] OSM raster base, desaturated (same raster paint), attribution "© OpenStreetMap-bidragsydere"
- [x] Initial view center [10.3, 56.15], zoom 6.25, min 5.5, max 17; navigation control without compass, top right
- [x] One GeoJSON source per layer; same layer stack: placename dots < mounds < placename labels < runestones < churches
- [x] Mounds coloured by protection, zoom-interpolated radius/opacity/stroke
- [x] Placename dots and labels (minzoom 8, Noto Sans glyphs) coloured by period
- [x] Runestone canvas icons: outlined (historical location) vs filled (current location)
- [x] Churches purple circles
- [x] No clustering; filtering in JS then `setData` (now only for the layer whose filters changed)
- [x] Pointer cursor on hover over any site layer

## Detail panel

- [x] Opens on click of any site layer; close button "×" (`aria-label="Luk detaljer"`)
- [x] Period tag ("Udateret navn" for undated placenames), title fallbacks (name → anlægsbetegnelse → type → "Historisk lokalitet")
- [x] Per-type rows (mound, runestone, placename, church) with "Ikke angivet" fallback
- [x] Source link per type (Wikidata / OpenStreetMap / Fund og Fortidsminder / generic), using the site URL when present

## Loading / error

- [x] Spinner "Henter kortets lokaliteter" while loading
- [x] Error box "Kortdata kunne ikke indlæses" (hint text updated, see below)

## Contribution CTA and credits

- [x] "Vær med" block: CTA to new GitHub issue, repo link, LinkedIn link
- [x] Footer source credits (hidden on mobile)

## Intentional differences

- Error hint now says `make data` / `make dev` (the old `uv run oldtidskort map` command no longer exists).
- The fallback that loaded `../data/processed/*.geojson` when `./data/lokaliteter.json` was missing is dropped; `oldtidskort site data` writes `public/data/lokaliteter.json` for both dev and build.
- The data download starts in parallel with map initialisation instead of after the map's `load` event.
- The "Til" tab badge is green immediately rather than only after data has loaded.
- `role="tablist"` sits on a `<div>` and tab panels are `<div>`s (was `<nav>` / `<section>`); Svelte's a11y checker rejects interactive roles on those elements. Classes and ids are unchanged.
- Cache-busting `?v=` stamps are gone: Vite content-hashes the JS/CSS bundles.

## Known pre-existing gaps (unchanged)

- The placename "Datering" row is always "Ikke angivet": `year_from`/`year_to` are not part of the compact row format, so the frontend never receives them. The formatter reads them from the properties or `details` if the data contract ever adds them.
- The `.layer.off` CSS rules were never applied by the old app and still are not.
- No URL/hash state and no Escape-to-close for the detail panel (neither existed before).
