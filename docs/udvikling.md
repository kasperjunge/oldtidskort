# Udvikling

Denne guide beskriver, hvordan du sætter projektet op, kører det lokalt,
tester det og udvider det med nye datakilder og kortlag. Se
[arkitektur.md](arkitektur.md) for overblikket over dataflowet.

## Krav

- [uv](https://docs.astral.sh/uv/) — styrer Python (3.11 eller nyere) og
  Python-afhængighederne.
- Node.js 22.12 eller nyere (22 LTS eller 24 LTS) og npm. Versionen er fastlagt i `web/.nvmrc`
  (`nvm use` i `web/` vælger den).
- `make`.

## Kom i gang

```bash
make setup   # uv sync --extra dev, npm ci i web/ og pre-commit-hooks
make data    # hent kilder og byg alle kortlag i data/processed/
make dev     # skriv web/public/data/lokaliteter.json og start Vite
```

`make data` henter første gang alle kilder, hvilket tager et stykke tid (Fund
og Fortidsminder er over 100.000 punkter). Rådata caches i `data/raw/`, så
næste kørsel er hurtig. Vite-serveren genindlæser ved ændringer i `web/src/`;
har du bygget nye data, så kør `make site-data` og genindlæs siden.

## Makefile-mål

`make` uden argumenter (eller `make help`) viser listen.

| Mål | Hvad det gør |
| --- | --- |
| `make setup` | Installerer Python-afhængigheder med dev-ekstraer, web-afhængigheder (`npm ci`) og pre-commit-hooks. |
| `make data` | `uv run oldtidskort build all` — bygger alle kortlag og det samlede datasæt med cache. |
| `make data-refresh` | Som `make data`, men henter alle kilder på ny. |
| `make site-data` | `uv run oldtidskort site data` — skriver `web/public/data/lokaliteter.json`. |
| `make dev` | Skriver kortdata og starter Vite-udviklingsserveren. |
| `make site` | Skriver kortdata, bygger sitet til `web/dist/` og validerer det. |
| `make preview` | Serverer det byggede `web/dist/` lokalt med `vite preview`. |
| `make lint` | `ruff check`, `ruff format --check`, `svelte-check` og `prettier --check`. |
| `make format` | Formaterer Python- og webkode og retter sikre lint-fejl. |
| `make typecheck` | `mypy src`. |
| `make test` | `pytest` og `vitest`. |
| `make e2e` | Playwright-røgtesten mod et produktionsbuild. |
| `make check` | `lint`, `typecheck` og `test`. Skal være grøn før et pull request. |

## Kommandolinjen

Alle kommandoer køres med `uv run oldtidskort …`; `--help` virker på hvert
niveau.

| Kommando | Hvad den gør |
| --- | --- |
| `oldtidskort sources` | Lister datakilderne med licens og kilde-URL samt research-målet `runestones`. |
| `oldtidskort build <navn>` | Bygger én kilde fra `oldtidskort sources` til `data/processed/<navn>.geojson` og `.parquet`. |
| `oldtidskort build runestones` | Bygger runestensresearchen: `data/derived/runestones/*.csv` og `data/processed/runesten_lokationer.geojson`. Henter rådatafilen fra Fund og Fortidsminder, hvis den mangler. |
| `oldtidskort build map` | Bygger præcis de fire lag, kortet viser (`fund_og_fortidsminder`, `bynavne_osm`, `kirker_osm` og til sidst `runestones`). Deploy-workflowet bruger `build map --refresh`. |
| `oldtidskort build all` | Bygger alle kilder, det samlede `alle_lokaliteter` og til sidst runestensresearchen. |
| `oldtidskort build … --refresh` | Henter kildedata på ny i stedet for at bruge cachen i `data/raw/`. |
| `oldtidskort site data [--out STI]` | Skriver det kompakte `lokaliteter.json` (standard: `web/public/data/lokaliteter.json`). Fejler med besked om, hvilken `build`-kommando der mangler. |
| `oldtidskort site validate [MAPPE]` | Tjekker et bygget site (standard: `web/dist`): `index.html` med prerenderet indhold, dataformat og et minimumsantal punkter af hver type (`MIN_COUNTS` i `site.py`, ca. 80 % af det nuværende antal; `--no-min-counts` kræver kun ét punkt af hver type). Udskriver antal og filstørrelse. |
| `oldtidskort inspect [kilde]` | Viser, hvilke WFS-lag en kilde faktisk tilbyder (fejlsøgning). |

Bemærk, at `oldtidskort build runestones --refresh` alene genhenter Wikidata og
Runor, men genbruger den cachede fil fra Fund og Fortidsminder. Brug
`oldtidskort build all --refresh` (eller `make data-refresh`) for at hente alt.

Projektroden findes automatisk ud fra arbejdsmappen. Sæt `OLDTIDSKORT_ROOT` for
at pege på en anden rod, fx i tests.

## Tests

### Python

```bash
uv run pytest
```

Testene i `tests/` kører uden netværk. Parserne testes mod gemte, rigtige
kildesvar i `tests/fixtures/`, og CLI-testene kører mod en midlertidig rod via
`OLDTIDSKORT_ROOT`.

### Web: enhedstests

```bash
npm --prefix web run test
```

Vitest-tests ligger ved siden af koden som `web/src/**/*.test.ts` og dækker
udfoldning af rækker, tekster i detaljepanelet og filtrene.

### Web: Playwright-røgtest

```bash
(cd web && npx playwright install chromium)   # første gang
make e2e
```

Testen bygger sitet og kører det med `vite preview` på port 4317 (ikke Vites
standardport 4173, så en kørende `make preview` aldrig bliver testet ved en fejl). Den kræver
**ikke** rigtige data: `web/e2e/helpers.ts` opsnapper forespørgslen efter
`data/lokaliteter.json` og svarer med det faste testdatasæt
`web/e2e/fixtures/lokaliteter.json` (et par rækker af hver type). Kortfliser
erstattes af tomme billeder, og fonte af tomme svar, så testen heller ikke
kræver netværk. Udvid testdatasættet, hvis du tilføjer en ny type eller et nyt
filter.

## Lint, formatering og pre-commit

- Python: `ruff` (regler i `pyproject.toml`) og `mypy` med 0 fejl.
- Web: `svelte-check` (TypeScript og Svelte) og `prettier`.
- `make lint` tjekker, `make format` retter.

`make setup` installerer pre-commit-hooks fra `.pre-commit-config.yaml`
(ruff, prettier for `web/` og generelle filtjek). Kør dem på alle filer med:

```bash
uvx pre-commit run --all-files
```

## Tilføj en ny datakilde

1. **Adapter.** Opret `src/oldtidskort/sources/<kilde>.py` med en klasse, der
   opfylder `Source`-protokollen i `sources/base.py`: attributterne `name`,
   `license` og `homepage` samt metoderne
   `fetch(raw_dir, refresh=False) -> Path` (hent og cache rådata i
   `data/raw/`) og `parse(raw_path) -> Iterator[Site]` (oversæt til `Site`).
   Brug `sources/kirker.py` som skabelon.
2. **Registrér.** Kald `register(MinKilde())` nederst i modulet, og importér
   modulet i `sources/__init__.py`. Kilden dukker så op i
   `oldtidskort sources` og bygges af `oldtidskort build <name>` og
   `build all`.
3. **`site_type`.** Genbrug en eksisterende `SiteType` i `core/models.py`, eller
   tilføj en ny værdi. Værdierne er danske, fordi de er en del af
   datakontrakten med kortet.
4. **Perioder.** Brug `parse_period()` til fritekst og `period_for_year()` til
   årstal (`core/periods.py`).
5. **Tests.** Gem et lille, rigtigt kildesvar i `tests/fixtures/` og skriv
   parsertests i `tests/test_sources.py`. Testene må ikke kræve netværk.
6. **Dokumentation.** Beskriv kilden, adgang, licens og faldgruber i
   [kilder.md](kilder.md).
7. **På kortet?** Skal kilden vises på kortet, så tilføj dens GeoJSON-fil og
   build-kommando i `LAYERS` i `src/oldtidskort/site.py`, overvej
   `REQUIRED_KINDS`, og følg afsnittet nedenfor.

Før en kilde publiceres: afklar licens, kreditering, opdateringskadence og et
stabilt id (se “Kildekrav” i [kilder.md](kilder.md)).

## Tilføj et kortlag eller en fane i web-appen

Lagene er beskrevet datadrevet, men et nyt lag berører flere filer:

1. `web/src/lib/data/types.ts` — tilføj den nye `SiteType` og eventuelle
   kildefelter i `SiteDetails`.
2. `web/src/lib/data/constants.ts` — tilføj nøglen i `LAYER_KEYS` (faneorden),
   en `LayerDefinition` i `LAYERS` og navnet i `TYPE_NAMES`.
3. `web/src/lib/data/expand.ts` — løft felter, som filtre eller kortstil skal
   bruge, op på feature-niveau (og i `SiteProperties` i `types.ts`).
4. `web/src/lib/filters/filters.ts` — filtertype, `FilterState`,
   `defaultFilters()`, `matchesLayerFilters()` og `groupByLayer()`.
5. `web/src/lib/map/layers.ts` — MapLibre-lagene i `addSiteLayers()`. Lagenes
   id'er skal stemme med `mapLayers` i `constants.ts`.
6. `web/src/lib/components/Layers.svelte` — et `LayerPanel` med lagets filtre.
7. `web/src/lib/data/format.ts` — rækker i detaljepanelet.
8. `web/src/app.css` — farve til `legend-dot`, og
   `web/src/lib/components/SourceCredits.svelte` — kreditering af kilden.
9. Tests: rækker i `web/e2e/fixtures/lokaliteter.json`, enhedstests ved siden
   af ændrede moduler og gerne en ny sag i `web/e2e/smoke.spec.ts`.

Al tekst i brugerfladen er på dansk; kode, kommentarer og identifiers er på
engelsk.

## Deploy

GitHub Actions bygger og udgiver sitet (`.github/workflows/deploy.yml`):

- ved hvert push til `main`,
- hver mandag kl. 04:00 UTC (ugentlig dataopdatering),
- manuelt: fanen **Actions** → **Deploy** → **Run workflow** — eller
  `gh workflow run deploy.yml`.

Workflowet kører først hele CI (`ci.yml` som genbrugeligt workflow) og
fortsætter kun, hvis den består. Derefter kører det `oldtidskort build map
--refresh`, `oldtidskort site data`, `npm run build` og `oldtidskort site
validate web/dist`, udgiver `web/dist` med `actions/deploy-pages` og
verificerer, at den offentlige datafil har samme SHA-256 som den byggede.
`site validate` afviser data med færre punkter end minimumsantallene i
`site.py` (`MIN_COUNTS`), så et ufuldstændigt svar fra en kilde ikke bliver
udgivet automatisk.

**Forudsætning:** Repoets Pages-indstilling skal stå på kilden **GitHub
Actions** (Settings → Pages → Source). Med den gamle kilde, grenen `gh-pages`,
kan workflowet ikke udgive. Tjek og skift én gang med:

```bash
gh api repos/kasperjunge/oldtidskort/pages --jq .build_type   # skal give "workflow"
gh api -X PUT repos/kasperjunge/oldtidskort/pages -f build_type=workflow
```

Grenen `gh-pages` kan slettes, når det første deploy via Actions er gået
igennem.

GitHub slår den ugentlige kørsel fra, hvis repoet har været uden aktivitet i
60 dage. Slå den til igen med `gh workflow enable deploy.yml`.

`make site && make preview` giver lokalt det samme site, som workflowet
udgiver (blot med din lokale datacache).

## Fejlfinding

**`Missing processed data: …`** fra `oldtidskort site data` eller `make dev`:
kortlagene er ikke bygget. Kør den `build`-kommando, fejlen nævner, eller
`make data`.

**Kortet siger, at data ikke kunne hentes:** `web/public/data/lokaliteter.json`
mangler. Kør `make data` og derefter `make dev` (eller `make site-data`).

**En kilde svarer ikke eller har skiftet format:** prøv igen senere, eller brug
`oldtidskort inspect fund_og_fortidsminder` for at se, hvilke WFS-lag serveren
tilbyder. Se [kilder.md](kilder.md) for kendte faldgruber. Pipelinen
overskriver ikke eksisterende output, hvis en kilde ikke giver nogen gyldige
punkter.

**Forkert Node-version:** `npm ci` eller Vite fejler på Node under 22.12. Brug
`nvm use` i `web/`.

**Playwright finder ingen browser:** kør `cd web && npx playwright install
chromium` (i CI med `--with-deps`).

**Port 4317 er optaget under `make e2e`:** Playwright starter altid sin egen
server på porten og genbruger ikke en kørende. Stop den proces, der bruger
porten (fx en hængende tidligere testkørsel).

**`site validate` fejler med `No features of type: …`:** et af kortlagene er
tomt. Byg det pågældende lag på ny og tjek kildens output i `data/processed/`.
