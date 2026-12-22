# Arkitektur

Oldtidskort består af to dele, der kun er forbundet gennem én datafil:

1. En **Python-datapipeline** (`src/oldtidskort/`, kommandoen `oldtidskort`),
   der henter de offentlige kilder, normaliserer dem til én fælles datamodel og
   skriver GeoJSON og Parquet.
2. En **statisk web-app** (`web/`, Svelte 5 + Vite + TypeScript + MapLibre GL),
   der henter én kompakt JSON-fil og tegner kortet i browseren.

Der er ingen server: det færdige site er statiske filer på GitHub Pages.

## Dataflow

```mermaid
flowchart LR
    subgraph Kilder
        FF[Fund og Fortidsminder<br/>WFS]
        WD[Wikidata<br/>SPARQL]
        RU[Runor<br/>REST]
        OSM[OpenStreetMap<br/>Overpass]
    end

    subgraph Pipeline["Python: src/oldtidskort"]
        AD["sources/*<br/>adaptere → Site"]
        RS["research/runestones/<br/>runestensresearch"]
        PL["pipeline.py<br/>validér + skriv"]
        SD["site.py<br/>kompakte kortdata"]
    end

    CUR[("data/curated/<br/>placename_suffixes")]
    RAW[("data/raw/<br/>cache")]
    DER[("data/derived/runestones/<br/>*.csv")]
    PROC[("data/processed/<br/>*.geojson + *.parquet")]
    JSON[("web/public/data/<br/>lokaliteter.json")]

    FF & WD & RU & OSM --> RAW
    RAW --> AD
    CUR --> AD
    AD --> PL --> PROC
    RAW --> RS
    RS --> DER
    RS --> PROC
    PROC --> SD --> JSON
    JSON --> SPA["web/: Svelte-SPA<br/>(Vite-build → web/dist)"]
    SPA --> GHP["GitHub Pages"]
```

Trin for trin:

1. **Hent** — hver kilde i `sources/` implementerer `fetch()`, der gemmer
   kildens rå svar i `data/raw/` og genbruger filen, medmindre der køres med
   `--refresh`.
2. **Normalisér** — `parse()` oversætter rådata til `Site`-objekter
   (`core/models.py`). Bynavne dateres via de kuraterede endelser i
   `data/curated/placename_suffixes/` (`core/placenames.py`).
3. **Validér og skriv** — `pipeline.py` fjerner dubletter og punkter uden for
   Danmark og skriver `data/processed/<kilde>.geojson` og `.parquet`.
   `oldtidskort build all` skriver desuden det samlede
   `alle_lokaliteter.geojson`/`.parquet`.
4. **Runestensresearch** — `oldtidskort build runestones` kombinerer Wikidata,
   Runor og Fund og Fortidsminders rå fil til de relationelle CSV-tabeller i
   `data/derived/runestones/` og
   `data/processed/runesten_lokationer.geojson` (ikke på kortet). Den kræver derfor, at
   rådatafilen fra `fund_og_fortidsminder` findes (den hentes, hvis den mangler), og
   `build all` kører den til sidst.
5. **Kortdata** — `oldtidskort site data` (`site.py`) læser gravhøjslaget og
   skriver én kompakt fil, `web/public/data/lokaliteter.json`.
6. **Web-app** — Vite bygger `web/` til `web/dist/`. Alt i `web/public/`
   (inklusive datafilen) kopieres uændret med, og appen henter data fra den
   relative sti `./data/lokaliteter.json`. Byggetrinnet prerenderer appen ind
   i `index.html` (`web/vite.config.ts`), så overskrift, tekst og links findes
   uden JavaScript; `src/main.ts` hydrerer markuppen i browseren.
7. **Deploy** — GitHub Actions validerer `web/dist` med
   `oldtidskort site validate` og udgiver mappen på GitHub Pages.

## Kortlag og kildefiler

Kortet viser kun gravhøje. `lokaliteter.json` bygges af én fil i
`data/processed/` (`LAYERS` i `site.py`):

| Kortlag | Fil | Bygges af | `site_type` |
| --- | --- | --- | --- |
| Gravhøje | `fund_og_fortidsminder.geojson` | `oldtidskort build fund_og_fortidsminder` | `gravhoej` |

Pipelinen kan stadig bygge runesten (`build runestones` og Wikidata-kilden
`runesten`), bynavne (`bynavne_osm`) og kirker (`kirker_osm`). De indgår i
`build all` og det samlede `alle_lokaliteter`, men ikke i kortdata. Web-appen
ignorerer rækker af andre typer, hvis de skulle komme med i datafilen.

## Dataformatet `oldtidskort-v2`

`lokaliteter.json` er et JSON-objekt med to nøgler:

```json
{
  "format": "oldtidskort-v2",
  "features": [
    [10.123456, 56.123456, "fund_og_fortidsminder:1234", "gravhoej", null,
     "Rundhøj", "bronzealder", "Bronzealder", "https://...",
     {"anlaegsbetegnelse": "Rundhøj", "fredet": true}, "Aarhus"]
  ]
}
```

Hver række i `features` er et array med faste positioner. Rækkefølgen er en
kontrakt mellem `compact_feature` i `src/oldtidskort/site.py` og `CompactRow`
i `web/src/lib/data/types.ts` — ændres den ene, skal den anden følge med, og
formatnavnet bør så skifte.

| Indeks | Felt | Type | Indhold |
| --- | --- | --- | --- |
| 0 | `lon` | tal | Længdegrad i WGS84, afrundet til 6 decimaler |
| 1 | `lat` | tal | Breddegrad i WGS84, afrundet til 6 decimaler |
| 2 | `id` | tekst | Stabilt id, `<kilde>:<kildens id>` |
| 3 | `site_type` | tekst | `gravhoej` (kontrakten tillader også `runesten`, `bynavn` og `kirke`, men kortet viser kun gravhøje) |
| 4 | `name` | tekst/null | Navn |
| 5 | `description` | tekst/null | `extra.anlaegsbetegnelse`, hvis den findes, ellers `description` |
| 6 | `period` | tekst | Normaliseret periode: `stenalder`, `bronzealder`, `jernalder`, `vikingetid`, `middelalder`, `renaessance` eller `ukendt` |
| 7 | `period_raw` | tekst/null | Kildens egen dateringstekst |
| 8 | `url` | tekst/null | Link til kildens registrering |
| 9 | `details` | objekt | Kildespecifikke felter (`extra`), fx `fredet`, `stednr`, `katalognummer`, `location_role`, `suffix_family`, `confidence`, `denomination` |
| 10 | `municipality` | tekst/null | Kommune |

Browseren udfolder rækkerne til GeoJSON-features i
`web/src/lib/data/expand.ts` og løfter de felter, filtrene bruger (fx
`protected`, `location_role`, `suffix_family`, `confidence`), op på
feature-niveau.

## Hvor data ligger

| Mappe | Indhold | Committet? |
| --- | --- | --- |
| `data/curated/` | Håndkuraterede datasæt, der rettes af mennesker og reviewes i pull requests. I dag `placename_suffixes/`. | Ja |
| `data/derived/runestones/` | Genereret snapshot af runestensresearchen fra `oldtidskort build runestones`. Committes, så ændringer kan reviewes som diff — men redigeres aldrig i hånden. | Ja |
| `data/raw/` | Cache med kildernes rå svar. | Nej |
| `data/interim/` | Mellemresultater. | Nej |
| `data/processed/` | GeoJSON og Parquet fra pipelinen. | Nej |
| `web/public/data/` | `lokaliteter.json` fra `oldtidskort site data`. | Nej |
| `web/dist/` | Det byggede site. | Nej |
| `web/e2e/fixtures/` | Lille, fast testdatasæt til Playwright-testene. | Ja |
| `tests/fixtures/` | Faste rå kildesvar til Python-testene. | Ja |

Alle stier beregnes ét sted, i `src/oldtidskort/paths.py`. Projektroden er
`OLDTIDSKORT_ROOT`, hvis variablen er sat, ellers den nærmeste mappe opad fra
den aktuelle arbejdsmappe med en `pyproject.toml` for projektet `oldtidskort`,
og til sidst den checkout, pakken er installeret fra (kun ved en redigerbar
installation som `uv sync`). Findes ingen af dem, fejler kommandoerne med en
besked om at køre i repoet eller sætte `OLDTIDSKORT_ROOT`.

## Web-appen

```text
web/
  index.html              SEO-, Open Graph- og JSON-LD-metadata
  src/main.ts             starter (hydrerer) appen
  src/App.svelte          layout: panel (sidebar / bundpanel på mobil), kort
  src/app.css             al styling
  src/lib/data/           datakontrakt, udfoldning, indlæsning, tekster
  src/lib/filters/        rene filter- og tællefunktioner
  src/lib/map/            baggrundskort og MapLibre-lag
  src/lib/state/          app-tilstand med Svelte 5-runes
  src/lib/components/     Svelte-komponenter
  public/                 kopieres uændret til web/dist
  e2e/                    Playwright-røgtest
```

Næsten 100.000 punkter holdes uden for Svelte-reaktiviteten. De filtreres i
JavaScript og sendes kun til MapLibre igen, når et filter ændres. Panorering
opdaterer kun tælleren.

På skærme under 720 px fylder kortet hele skærmen, og panelet bliver et
bundpanel med en sammenfatningslinje (antal i kortudsnittet og knappen
**Filtre**). Detaljepanelet vises også som bundpanel. Kortet kan ikke drejes
eller vippes, tryk rammer den nærmeste høj inden for 14 px, og den valgte høj
markeres med en ring. Brudpunktet findes både i `src/app.css` og
`src/lib/state/media.ts`.

## Deploy

`.github/workflows/deploy.yml` kører ved push til `main`, hver mandag kl. 04:00
UTC og manuelt (`workflow_dispatch`). Først kører hele CI som genbrugeligt
workflow. Byggejobbet henter derefter gravhøjsdata på ny (`oldtidskort
build map --refresh`), skriver kortdata, bygger web-appen, validerer `web/dist`
(inklusive minimumsantal punkter pr. type) og uploader den som Pages-artefakt. Deployjobbet udgiver
med `actions/deploy-pages` og sammenligner til sidst SHA-256 af den offentlige
`data/lokaliteter.json` med den byggede.

`.github/workflows/ci.yml` kører lint, typetjek og tests for både Python og web
samt Playwright-røgtesten på pull requests og push til `main`, og deploy-workflowet
kalder den før hvert deploy.
