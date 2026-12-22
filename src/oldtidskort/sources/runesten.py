"""Runestones from Wikidata (the simple map source).

Danmarks Runeindskrifter (runer.ku.dk) has no public API, so the primary source
is Wikidata: runestones and runic inscriptions in Denmark usually have a DR
number, a coordinate and a dating, and the data is CC0. A hand-maintained CSV
in `data/raw/runesten.csv` supplements/overrides Wikidata where it is lacking.

The documented runestone research layer shown on the map is built separately
by `oldtidskort build runestones` (see `oldtidskort.research.runestones`).
"""

from __future__ import annotations

import csv
import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

from ..core.http import client, request
from ..core.models import Period, Site, SiteType
from ..core.periods import parse_period, period_for_year
from ..core.wikidata import SPARQL_URL, catalog_key, entity_id, parse_point
from .base import register

# Q24566025 = Nordic runestone; P17 = country, Q35 = Denmark.
# P625 = coordinate, P1261 = Rundata catalogue number (e.g. DR 42).
QUERY = """
SELECT ?item ?itemLabel ?coord ?inception ?admin ?adminLabel ?catalog WHERE {
  ?item wdt:P31 wd:Q24566025 ;
        wdt:P17 wd:Q35 ;
        wdt:P625 ?coord .
  OPTIONAL { ?item wdt:P571 ?inception . }
  OPTIONAL { ?item wdt:P131 ?admin . }
  OPTIONAL { ?item wdt:P1261 ?catalog . }
  SERVICE wikibase:label { bd:serviceParam wikibase:language "da,en". }
}
"""

CSV_COLUMNS = ("dr_nummer", "navn", "lon", "lat", "datering", "kommune", "kilde_url")


class Runesten:
    name = "runesten"
    license = "CC0 1.0 (Wikidata); kuraterede rækker: se kilde_url"
    homepage = "https://www.wikidata.org/"

    def fetch(self, raw_dir: Path, refresh: bool = False) -> Path:
        raw_dir.mkdir(parents=True, exist_ok=True)
        target = raw_dir / f"{self.name}.json"
        if target.exists() and not refresh:
            return target
        with client() as http:
            response = request(
                http,
                "GET",
                SPARQL_URL,
                params={"query": QUERY, "format": "json"},
                headers={"Accept": "application/sparql-results+json"},
            )
        target.write_bytes(response.content)
        return target

    def parse(self, raw_path: Path) -> Iterator[Site]:
        wikidata = list(self.parse_wikidata(raw_path))
        curated = list(self.parse_csv(raw_path.parent / "runesten.csv"))
        curated_by_catalog = {
            catalog_key(site.source_id): site for site in curated if catalog_key(site.source_id)
        }

        used_catalogs: set[str] = set()
        for site in wikidata:
            catalog = catalog_key(site.extra.get("katalognummer"))
            override = curated_by_catalog.get(catalog)
            if override is None:
                yield site
                continue
            used_catalogs.add(catalog)
            # Keep the Wikidata QID as the stable id, but let the curated row
            # correct the fields that are actually filled in in the CSV.
            updates: dict[str, Any] = {
                field: value
                for field, value in override.model_dump().items()
                if value not in (None, "", {})
                and field not in {"id", "source", "source_id", "extra"}
            }
            updates["extra"] = {**site.extra, "katalognummer": override.source_id}
            updates["license"] = f"{site.license}; kurateret supplement"
            yield site.model_copy(update=updates)

        for site in curated:
            if catalog_key(site.source_id) not in used_catalogs:
                yield site

    def parse_wikidata(self, raw_path: Path) -> Iterator[Site]:
        payload = json.loads(raw_path.read_text(encoding="utf-8"))
        for row in payload.get("results", {}).get("bindings", []):
            coords = parse_point(row["coord"]["value"])
            if coords is None:
                continue
            lon, lat = coords
            qid = entity_id(row["item"]["value"])
            inception = row.get("inception", {}).get("value")
            catalog = row.get("catalog", {}).get("value")
            yield Site(
                id=f"{self.name}:{qid}",
                source=self.name,
                source_id=qid,
                site_type=SiteType.RUNESTEN,
                name=row.get("itemLabel", {}).get("value"),
                lon=lon,
                lat=lat,
                # By far most Danish runestones are Viking Age; only an explicit
                # dating may override that assumption.
                period_raw=inception,
                period=period_for_year(_year(inception)) if inception else Period.VIKINGETID,
                year_from=_year(inception),
                municipality=row.get("adminLabel", {}).get("value"),
                url=row["item"]["value"],
                license="CC0 1.0 (Wikidata)",
                extra={"katalognummer": catalog},
            )

    def parse_csv(self, csv_path: Path) -> Iterator[Site]:
        if not csv_path.exists():
            return
        with csv_path.open(encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                dating = row.get("datering")
                yield Site(
                    id=f"{self.name}:{row['dr_nummer']}",
                    source=self.name,
                    source_id=row["dr_nummer"],
                    site_type=SiteType.RUNESTEN,
                    name=row.get("navn") or None,
                    lon=float(row["lon"]),
                    lat=float(row["lat"]),
                    period_raw=dating,
                    period=parse_period(dating) if dating else Period.VIKINGETID,
                    municipality=row.get("kommune") or None,
                    url=row.get("kilde_url") or None,
                    license="kurateret",
                )


def _year(value: str | None) -> int | None:
    """Wikidata dates are ISO 8601, possibly with a negative year."""
    if not value:
        return None
    head = value.lstrip("+")
    digits = head[:4]
    return int(digits) if digits.isdigit() else None


register(Runesten())
