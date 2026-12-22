# Paritetstjekliste for frontenden

Oversigt over den oprindelige vanilla-frontend (`web/index.html`, `web/app.js`
og `web/style.css` på `main`) og dens status i Svelte 5-appen.
Verificeret ved at sammenligne Playwright-skærmbilleder af den gamle og den nye
frontend pixel for pixel med samme testdata (`web/e2e/fixtures/lokaliteter.json`)
på desktop (1440x900) og mobil (390x844): startvisning, to aktive lag og
detaljepanelet for alle typer af lokaliteter. Alle var identiske. Sidst
gentaget efter opgraderingen til `maplibre-gl@5.24.2` (desktop: startvisning,
to lag og detaljepanel for en runesten; mobil: startvisning), igen uden en
eneste afvigende pixel.

## Dokumentets head og SEO

- [x] `lang="da"`, charset, viewport
- [x] Metabeskrivelse, titel og kanonisk URL
- [x] Open Graph-tags (type, locale, site_name, url, title, description, image + størrelse + alt)
- [x] `twitter:card`
- [x] Preconnects til Google Fonts + DM Sans (400/500/600) og Newsreader (500/600, opsz)
- [x] JSON-LD-blok med `WebApplication` og `Dataset` (flyttet fra slutningen af body til head; indholdet er uændret)
- [x] MapLibre-CSS (bundlet fra npm-pakken `maplibre-gl` i stedet for unpkg)
- [x] Panelets tekst og links findes uden JavaScript: byggetrinnet prerenderer
      appen ind i `index.html` (`web/vite.config.ts`), og `src/main.ts`
      hydrerer den. `oldtidskort site validate` afviser et build uden `<h1>`,
      og Playwright-testen "without JavaScript" tjekker overskrift, intro, faner
      og links.
- [x] `og.jpg` serveres fra sitets rod (`public/og.jpg`)
- [x] `robots.txt` og `sitemap.xml` (nu statiske filer i `public/`; sitemap har ingen `lastmod`)
- [x] `.nojekyll` er droppet: ikke nødvendig med `actions/deploy-pages` (bevidst)

## Layout og styling

- [x] Grid-layout: sidepanel på 340px + kort, fanelinje øverst over kortkolonnen
- [x] `style.css` er overført uændret til `src/app.css` (samme farver, typografi, afstande og kaskaderækkefølge); ubrugte `.filters`-regler er fjernet (intet element brugte dem)
- [x] Mobillayout (<= 720px): faner øverst, kompakt panel (højst 40vh), kort nedenunder; yderligere stramning <= 420px
- [x] Signaturprikker pr. lag (gravhøj: cirkel, runesten: rombe, bynavn: trefarvet, kirke: cirkel)
- [x] Kirkelagets række i panelet har ingen signaturprik (som før; fanen har en)
- [x] Focus-visible-outlines på knapper, select-felter og afkrydsningsfelter

## Faner (Gravhøje, Runesten, Bynavne, Kirker)

- [x] `role="tablist"` / `role="tab"` / `role="tabpanel"`, `aria-controls`, `aria-selected`, `aria-labelledby`, roving `tabindex`
- [x] Tastatur: Venstre/Højre pil (med wraparound), Home og End flytter valg og fokus
- [x] Kun den valgte fanes panel vises; fanefokus og lagets synlighed er uafhængige
- [x] Fanens statusmærke "Til"/"Fra" + klassen `.enabled` (grønt mærke) følger lagets afkrydsning
- [x] Filtrene bevares, når man skifter fane (panelerne forbliver monteret)

## Lag og filtre

- [x] Afkrydsning pr. lag med `aria-label` "Vis <lag> på kortet"; Gravhøje er slået til fra start, de andre fra
- [x] Periodevalg pr. lag (Alle perioder, Stenalder … 1536 og senere, Ukendt / udateret)
- [x] Gravhøje: Fredningsstatus (alle / fredede / ikke-fredede)
- [x] Runesten: Stedvurdering (stedets rolle)
- [x] Bynavne: Navneendelse (alle / daterede / hver endelsesfamilie i data, sorteret efter dansk navn)
- [x] Bynavne: Sikkerhed (mindste sikkerhed: høj > middel > lav)
- [x] Noter til lagene (forbehold for bynavnes datering, note om kirker, "Fanerne skifter filtre …")
- [x] Et slukket lag tegner intet og tæller 0

## Tællere

- [x] Det store tal "punkter i kortudsnittet" = summen af matchende lokaliteter i kortudsnittet (`aria-live="polite"`)
- [x] Antal pr. lag i lagets række
- [x] "N registreringer i hele Danmark" i alt; "Indlæser det landsdækkende arkiv …" før indlæsning; "—" som pladsholder
- [x] Tællerne opdateres kun ved `moveend`; panorering sender aldrig data til kortet igen

## Kort

- [x] OSM-rasterkort som baggrund, afmættet (samme rastermaling), kreditering "© OpenStreetMap-bidragsydere"
- [x] Startvisning center [10.3, 56.15], zoom 6.25, min 5.5, maks 17; navigationskontrol uden kompas øverst til højre
- [x] Én GeoJSON-kilde pr. lag; samme lagrækkefølge: bynavneprikker < gravhøje < bynavneetiketter < runesten < kirker
- [x] Gravhøje farvet efter fredning, med zoomafhængig radius, gennemsigtighed og kant
- [x] Bynavneprikker og -etiketter (minzoom 8, Noto Sans-glyffer) farvet efter periode
- [x] Runestensikoner tegnet på canvas: omrids (historisk placering) og udfyldt (nuværende placering)
- [x] Kirker som lilla cirkler
- [x] Ingen klyngedannelse; filtrering i JavaScript og derefter `setData` (nu kun for det lag, hvis filtre ændres)
- [x] Pegefinger-markør ved hover over alle lokalitetslag

## Detaljepanel

- [x] Åbner ved klik på alle lokalitetslag; lukkeknap "×" (`aria-label="Luk detaljer"`)
- [x] Periodemærke ("Udateret navn" for udaterede bynavne), titel med fallback (navn → anlægsbetegnelse → type → "Historisk lokalitet")
- [x] Rækker pr. type (gravhøj, runesten, bynavn, kirke) med "Ikke angivet" som fallback
- [x] Kildelink pr. type (Wikidata / OpenStreetMap / Fund og Fortidsminder / generisk), med lokalitetens URL, når den findes

## Indlæsning og fejl

- [x] Spinner "Henter kortets lokaliteter" under indlæsning
- [x] Fejlboks "Kortdata kunne ikke indlæses" (hjælpeteksten er opdateret, se nedenfor)

## Opfordring til bidrag og kreditering

- [x] "Vær med"-blok: knap til nyt GitHub-issue, link til repoet, LinkedIn-link
- [x] Kildekreditering i bunden (skjult på mobil)

## Bevidste forskelle

- Fejlteksten nævner nu `make data` / `make dev` (den gamle kommando `uv run oldtidskort map` findes ikke længere).
- Fallbacket, der hentede `../data/processed/*.geojson`, når `./data/lokaliteter.json` manglede, er fjernet; `oldtidskort site data` skriver `public/data/lokaliteter.json` til både udvikling og build.
- Datahentningen starter samtidig med initialiseringen af kortet i stedet for efter kortets `load`-event.
- Fanens "Til"-mærke er grønt med det samme i stedet for først, når data er indlæst.
- `role="tablist"` sidder på en `<div>`, og fanepanelerne er `<div>`-elementer (var `<nav>` / `<section>`); Sveltes a11y-tjek afviser interaktive roller på de elementer. Klasser og id'er er uændrede.
- Cache-busting med `?v=` er væk: Vite giver JS- og CSS-filerne indholdsbaserede navne.
- Klik på overlappende lokaliteter åbner nu den øverst tegnede (kirke > runesten > bynavneetiket > gravhøj > bynavneprik), fundet med `queryRenderedFeatures`. Den gamle app registrerede én klikhandler pr. lag, og den sidste vandt (bynavn > runesten > gravhøj > kirke), uafhængigt af hvad der var tegnet øverst.
- Siden er prerenderet (se "Dokumentets head og SEO"), så panelet vises, før JavaScript-bundlen er indlæst. Uden JavaScript står spinneren "Henter kortets lokaliteter" som i den gamle statiske HTML.

## Kendte, eksisterende mangler (uændrede)

- Bynavnes "Datering"-række er altid "Ikke angivet": `year_from`/`year_to` indgår ikke i det kompakte rækkeformat, så frontenden modtager dem aldrig. Formatteringen læser dem fra properties eller `details`, hvis datakontrakten en dag får dem med.
- CSS-reglerne for `.layer.off` blev aldrig brugt af den gamle app og bruges stadig ikke.
- Ingen URL/hash-tilstand og ingen Escape for at lukke detaljepanelet (ingen af delene fandtes før).
