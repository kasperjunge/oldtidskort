# Oldtidskort — kort over Danmarks gravhøje

**Et åbent, interaktivt kort over næsten 100.000 registrerede gravhøje og gravminder i Danmark.**

[Åbn kortet →](https://kasperjunge.github.io/oldtidskort/)

[![Oldtidskort: tusindvis af registrerede gravhøje på et kort over Jylland](web/public/og.jpg)](https://kasperjunge.github.io/oldtidskort/)

Oldtidskort gør Slots- og Kulturstyrelsens landsdækkende data fra Fund og
Fortidsminder nemme at udforske. Zoom ind på dit lokalområde, filtrér efter
periode eller fredningsstatus, og tryk på en høj for at se registreringen og gå
videre til Fund og Fortidsminder.

Kortet viser blandt andet rundhøje, langhøje, dysser, jættestuer,
skibssætninger og gravpladser. Både fredede og ikke-fredede registreringer er
med. Det er et historisk register — ikke en garanti for, at et gravminde stadig
er synligt eller tilgængeligt i landskabet.

Kortet er bygget til at fungere lige godt på mobilen i felten som på en stor
skærm: På telefonen fylder kortet hele skærmen, filtrene ligger i et panel i
bunden, og knappen med sigtekornet viser, hvor du står — og dermed hvilke høje
der ligger lige i nærheden.

## Prøv det

Den nemmeste vej er den offentlige udgave på GitHub Pages:

**https://kasperjunge.github.io/oldtidskort/**

## Kør projektet lokalt

Du skal bruge [uv](https://docs.astral.sh/uv/), Node.js 22.12 eller nyere (22 LTS
eller 24 LTS; se `web/.nvmrc`) og `make`.

```bash
git clone https://github.com/kasperjunge/oldtidskort.git
cd oldtidskort
make setup   # Python- og npm-afhængigheder + pre-commit-hooks
make data    # hent kildedata og byg alle datasæt
make dev     # skriv kortdata og start Vite-udviklingsserveren
```

Første `make data` henter data fra alle kilder — Fund og Fortidsminder alene er
over 100.000 punkter, så det tager et stykke tid. Derefter genbruges den lokale
cache i `data/raw/`. Hent alt på ny med `make data-refresh`.

`make dev` skriver det kompakte kortdatasæt til
`web/public/data/lokaliteter.json` og starter Vite; åbn den adresse, Vite
skriver i terminalen (normalt `http://localhost:5173/`).

`make help` viser alle mål. Se [docs/udvikling.md](docs/udvikling.md) for
test, lint, kommandolinjen og fejlfinding.

## Hvad ligger der i projektet?

```text
src/oldtidskort/          Python-datapipeline og kommandolinjen `oldtidskort`
  core/                   fælles datamodel, geometri, perioder og output
  sources/                adaptere til de eksterne datakilder
  research/runestones/    den dokumenterede runestensresearch
  pipeline.py             hent → normalisér → validér → skriv
  site.py                 kompakte kortdata og validering af det byggede site
  paths.py                alle stier i repoet ét sted
  cli.py                  kommandolinjen
web/                      kortet: Svelte 5 + Vite + TypeScript + MapLibre
  src/                    app, komponenter, filtre og kortlag
  public/                 statiske filer (delebillede, robots.txt, sitemap.xml)
  e2e/                    Playwright-røgtest med fast testdata
data/
  curated/                håndkuraterede datasæt (committet)
  derived/                genererede snapshots, der committes (rediger ikke)
docs/                     arkitektur, udvikling, kilder, datamodel og research
tests/                    Python-tests med faste testdata
.github/workflows/        CI og deploy til GitHub Pages
Makefile                  alle udviklingskommandoer
```

Pipelinen gemmer GeoJSON til kortbrug og Parquet til analyse i
`data/processed/`. Rå og behandlede data (`data/raw/`, `data/interim/`,
`data/processed/`) bliver ikke committet. `data/curated/` indeholder de
håndkuraterede datasæt, der er en del af kildekoden — i dag bynavnenes
endelsesklassifikation. `data/derived/runestones/` er et committet, genereret
snapshot af runestensresearchen; det redigeres aldrig i hånden.

Se [docs/arkitektur.md](docs/arkitektur.md) for dataflowet fra kilde til kort.

## Deploy

Sitet bygges og udgives af GitHub Actions (`.github/workflows/deploy.yml`) ved
hvert push til `main`, automatisk hver mandag morgen og manuelt via
**Run workflow** under fanen Actions. Workflowet henter gravhøjsdata på ny,
bygger kortdata og web-appen, validerer buildet, udgiver det med
`actions/deploy-pages` og tjekker til sidst, at datafilen på det offentlige site
er den, der netop blev bygget.

Vil du se præcis det, der bliver udgivet, kan du bygge det lokalt:

```bash
make site      # kortdata + Vite-build + validering af web/dist
make preview   # servér web/dist lokalt
```

## Øvrige datasæt i pipelinen

Kortet viser kun gravhøje. Datapipelinen indeholder også datasæt, der ikke er på
kortet, men som kan bygges og bruges til analyse:

### Daterede bynavne

`oldtidskort build bynavne_osm` henter danske bebyggelser fra OpenStreetMap og daterer dem efter
navneendelsen ud fra det kuraterede datasæt i
`data/curated/placename_suffixes/`. `-lev`, `-inge` og `-um` hører til ældre
jernalder, `-by` og `-torp/-rup` til vikingetiden, `-rød` og `-tved` til
middelalderens rydningskolonisation.

Endelsen daterer **navnetypen, ikke bebyggelsen**: en landsby kan være ældre end
sit navn, og enkelte navne er sene efterligninger af et gammelt mønster. Hver
endelse har derfor en angivet sikkerhed. Læs
[datasættets README](data/curated/placename_suffixes/README.md) før brug.

### Dokumenteret runestensresearch

Runestensdatasættet bygges af `oldtidskort build runestones` ud fra Wikidata,
Samnordisk runtextdatabas (Runor) og Fund og Fortidsminder. Resultatet ligger i
`data/derived/runestones/` og skelner mellem oprindeligt opstillingssted,
fundsted, nuværende placering og endnu uklassificerede registerpunkter. Hvert
sted har metode, usikkerhed, begrundelse, kildeudsagn og reviewstatus. Se
[datasættets README](data/derived/runestones/README.md) før brug; importerede
rækker er ikke det samme som individuelt fagligt godkendte rækker.

Åbne forskningsspørgsmål, som datasættet kan bruges til, er samlet i
[docs/research/forskningsspoergsmaal.md](docs/research/forskningsspoergsmaal.md).

Se også [datakilder og kendte faldgruber](docs/kilder.md) og den
[fælles datamodel](docs/datamodel.md).

## Bidrag

Bidrag er velkomne — især forbedringer af typeudvælgelsen, datakvalitet,
tilgængelighed og kortoplevelsen. Læs [CONTRIBUTING.md](CONTRIBUTING.md), og
[åbn et issue](https://github.com/kasperjunge/oldtidskort/issues/new/choose)
med en fejl, et ønske, en idé eller en datafejl — gerne før større ændringer.
Du kan også fange mig på [LinkedIn](https://www.linkedin.com/in/kasper-juunge/).

## Data og kreditering

Gravhøjsdata kommer fra
[Fund og Fortidsminder](https://www.kulturarv.dk/fundogfortidsminder/) hos
Slots- og Kulturstyrelsen. Baggrundskortet er © OpenStreetMap-bidragsydere
(ODbL). Runestensresearchen i pipelinen bygger på Wikidata (CC0), Samnordisk
runtextdatabas og Fund og Fortidsminder; se
`data/derived/runestones/sources.csv`. Bynavne og kirker i pipelinen er ©
OpenStreetMap-bidragsydere (ODbL). Endelsesdateringen refererer dansk
navneforskning; se `data/curated/placename_suffixes/sources.csv`.
Projektets kildekode er udgivet under MIT-licensen; kildedata følger deres egne
vilkår og er ikke omfattet af MIT.
