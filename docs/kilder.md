# Datakilder

| Datasæt | Kilde | Adgang | Licens |
| --- | --- | --- | --- |
| Gravhøje | Fund og Fortidsminder (Slots- og Kulturstyrelsen) | WFS, punktlag findes via GetCapabilities | Offentlige data — kreditér styrelsen |
| Kirker | OpenStreetMap via Overpass | Overpass API (to spejle) | ODbL 1.0 — kreditering påkrævet |
| Runesten | Samnordisk runtextdatabas/Runor, Wikidata og Fund og Fortidsminder | REST, SPARQL og WFS | CC0-metadata + kildekreditering |
| Bynavne | OpenStreetMap via Overpass + kurateret endelsesklassifikation | Overpass API (to spejle) | ODbL 1.0 — kreditering påkrævet |

## Fund og Fortidsminder
Styrelsen har flyttet servicen mellem hosts gennem årene, så adapteren prøver
de kendte endpoints i rækkefølge og vælger punktlag ud fra GetCapabilities
frem for hardcodede lagnavne. Se hvad serveren rent faktisk tilbyder med:

```bash
uv run oldtidskort inspect fund_og_fortidsminder
```

Attributnavne varierer mellem lagene, så mapningen sker via alias-lister
(`FIELD_ALIASES`) og er case-insensitiv. Gravhøje udvælges på
`anlaegsbetegnelse` — udvid `barrow_terms`, hvis der mangler typer.

Nogle lag ignorerer `srsName` og svarer i UTM32N (EPSG:25832); det opdages på
koordinatstørrelsen og omprojiceres. Lat/lon-ombytning (kendt WFS 1.1.0-faldgrube)
rettes tilsvarende.

## Kirker
Overpass-forespørgslen tager `building=church|chapel`, `historic=church` og
kristne `place_of_worship`. Datering kommer fra `start_date`, som også kan være
et århundrede (`C12`); der bruges århundredets midte til periodebestemmelse,
mens `year_from` er århundredets første år.

Danmarks Kirker (Nationalmuseet) ville give langt bedre bygningsdatering, men
er ikke udgivet som maskinlæsbart datasæt.

## Runesten
Danmarks Runeindskrifter (runer.ku.dk) har ingen offentlig API. Wikidata-laget
henter nordiske runesten (Q24566025) i Danmark med koordinat og ofte DR-nummer (P1261).
Kun til dette rene Wikidata-lag (`runesten`), som ikke vises på kortet: lokale
tilføjelser kan lægges i den ikke-committede `data/raw/runesten.csv` med
kolonnerne `dr_nummer,navn,lon,lat,datering,kommune,kilde_url`. Hvis CSV og
Wikidata har samme DR-nummer (uanset mellemrum og store/små bogstaver),
overskriver CSV'ens udfyldte felter Wikidata uden at skabe en dublet.
Rettelser til kortets runesten skal i stedet ske i importlogikken i
`src/oldtidskort/research/runestones/`.

Det dokumenterede researchdatasæt bruger desuden Samnordisk runtextdatabases
officielle Runor-API, udgave 2020. Den kilde skelner mellem ældst belagte og
nuværende koordinater, oplyser proveniens, placering, bevaringsstatus og om en
placering udtrykkeligt er oprindelig. Fund og Fortidsminder importeres som
registerobservationer og sammenkobles kun med en sten via dokumenterede ID'er.

Researchdatasættet bygges med `uv run oldtidskort build runestones` og skrives
til `data/derived/runestones/` (genereret — rediger ikke i hånden) samt
kortlaget `data/processed/runesten_lokationer.geojson`, som er det, kortet
viser. Det rene Wikidata-lag (`oldtidskort build runesten`) bygges stadig og
indgår i det samlede `alle_lokaliteter`, men ikke i kortet.

## Bynavne
`place`-noderne `city|town|village|hamlet|suburb` hentes fra Overpass.
`isolated_dwelling` og `farm` udelades: de er så ujævnt kortlagt, at de ville
skævvride tætheden mellem landsdele.

Dateringen kommer ikke fra OSM, men fra `data/curated/placename_suffixes/`.
Endelsen matches på navnets sidste ord, længste endelse vinder, og der kræves
mindst to bogstavers stamme foran endelsen. `exceptions.csv` går forud for
automatikken.

Endelsen daterer navnetypen, ikke bebyggelsen, og navnelagenes grænser er
omdiskuterede i forskningen. Derfor har hver endelse et `confidence`-felt, som
kortet kan filtrere på, og navne uden match får `period = ukendt` frem for et
gæt. Godt halvdelen af de danske bebyggelsesnavne ender på naturord
(`-bjerg`, `-mose`, `-næs`) uden selvstændig datering — det er forventet.

Danmarks Stednavne (Navneforskning, KU) ville give autoriserede navneformer og
historiske belæg, men er ikke udgivet som et frit maskinlæsbart datasæt.

## Kildekrav
Før et datasæt publiceres: afklar licens, kreditering, opdateringskadence og et
stabilt id, der kan diffes mod forrige udgivelse.
