# Bidrag til Oldtidskort

Tak, fordi du vil hjælpe! Bidrag er velkomne — fra en rettet stavefejl eller en
fejlmeldt gravhøj til en ny datakilde. Især forbedringer af typeudvælgelsen,
datakvalitet, tilgængelighed og kortoplevelsen er værdifulde.

## Før du går i gang

- **Fejl, ønsker og datafejl:** [opret et issue](https://github.com/kasperjunge/oldtidskort/issues/new/choose)
  med den relevante skabelon. Ved datafejl er link til registreringen og
  koordinater en stor hjælp.
- **Større ændringer** (ny datakilde, nyt kortlag, ændringer i datamodellen
  eller dataformatet, nye afhængigheder): åbn et issue først, så vi kan blive
  enige om retningen, før du bruger tid på koden.
- Små rettelser kan gå direkte til et pull request.

## Sådan laver du et pull request

1. Fork repoet (eller opret en branch, hvis du har skriveadgang), og lav en
   branch fra `main`, fx `fix/runesten-koordinat` eller `feat/kirke-filter`.
2. Sæt projektet op og hent data — se [docs/udvikling.md](docs/udvikling.md):

   ```bash
   make setup
   make data
   make dev
   ```

3. Lav din ændring med tests. Hold pull requests små og fokuserede.
4. Kør `make check` — den skal være grøn. Har du ændret i web-appen, så kør
   også `make e2e`.
5. Opdatér dokumentationen, hvis du ændrer adfærd, kommandoer, datakilder eller
   dataformat.
6. Åbn et pull request mod `main`, og udfyld skabelonen.

CI kører lint, typetjek, tests og Playwright-røgtesten på alle pull requests.
Når et pull request er merget til `main`, udgiver GitHub Actions automatisk
sitet.

## Sprog

- **Kode er på engelsk:** identifiers, kommentarer, docstrings, CLI-hjælp, log-
  og fejlbeskeder, commit-beskeder og navne på workflow-trin.
- **Dokumentation er på dansk:** README, `docs/`, data-READMEs og GitHub-skabeloner.
- **Brugerfladen i web-appen er på dansk.**
- **Danske dataværdier og datanøgler bevares**, fordi de er en del af
  datakontrakten: `site_type`-værdier (`gravhoej`, `runesten`, `bynavn`,
  `kirke`), periodenøgler (`stenalder` … `ukendt`), kildenavne, CSV-kolonner,
  GeoJSON-egenskaber og filnavnet `lokaliteter.json`.

## Commit-beskeder

Vi bruger [Conventional Commits](https://www.conventionalcommits.org/) på
engelsk:

```text
feat(web): add parish filter to the church layer
fix(sources): handle missing municipality in Fund og Fortidsminder
docs: describe the oldtidskort-v2 row format
```

Almindelige typer: `feat`, `fix`, `docs`, `refactor`, `test`, `chore`, `ci`,
`build`, `perf`. Scope er valgfrit, fx `web`, `sources`, `pipeline`, `site`,
`runestones`, `data`.

## Data

- **Rediger aldrig `data/derived/` i hånden.** Filerne i
  `data/derived/runestones/` genereres af `oldtidskort build runestones`. Ret
  i stedet koden i `src/oldtidskort/research/runestones/` eller kilderne, og
  generér filerne på ny.
- **`data/curated/` er håndkurateret.** Ændringer i fx
  `data/curated/placename_suffixes/` skal begrundes med en kilde — tilføj den i
  `sources.csv`, og hold dig til datasættets README.
- **Commit ikke rådata eller genererede kortdata** (`data/raw/`,
  `data/interim/`, `data/processed/`, `web/public/data/`).
- **Licens:** Projektets kode er MIT-licenseret. Kildedata følger deres egne
  vilkår og er ikke omfattet af MIT: Fund og Fortidsminder (kreditér Slots- og
  Kulturstyrelsen), Wikidata (CC0), Samnordisk runtextdatabas og
  OpenStreetMap (ODbL, kreditering påkrævet). Nye kilder kræver afklaret
  licens og kreditering, før de publiceres — se “Kildekrav” i
  [docs/kilder.md](docs/kilder.md).
- Kopiér ikke tekst fra ophavsretligt beskyttede værker ind i repoet; henvis
  til dem.

## Adfærd

Vær venlig og konstruktiv. Vi er her for at gøre Danmarks oldtid lettere at
udforske.
