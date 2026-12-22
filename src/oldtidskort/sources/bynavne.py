"""Danish settlement names dated by their suffix.

Source: OpenStreetMap via Overpass. `place` nodes cover practically every
Danish town and village and are openly licensed. The dating does not come from
OSM but from the curated suffix dataset in `data/curated/placename_suffixes/`.

A place name is not a monument: the layer is included so the chronology of
settlement names can be compared with burial mounds and runestones on the
map's shared period axis. See the curated dataset's README for the caveats.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import httpx

from ..core.http import client, request
from ..core.models import Site, SiteType
from ..core.placenames import classify
from ..paths import PLACENAME_SUFFIXES_DIR
from .base import register

OVERPASS_URLS = (
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
)

#: Only actual settlements. `isolated_dwelling` and `farm` are left out: they
#: are unevenly mapped and would skew the density.
PLACE_RANKS = ("city", "town", "village", "hamlet", "suburb")

QUERY = """
[out:json][timeout:600];
area["ISO3166-1"="DK"][admin_level=2]->.dk;
(
  node["place"~"^(city|town|village|hamlet|suburb)$"]["name"](area.dk);
);
out center tags;
"""


def _population(tags: dict[str, Any]) -> int | None:
    value = (tags.get("population") or "").replace(".", "").replace(" ", "")
    return int(value) if value.isdigit() else None


class Bynavne:
    name = "bynavne_osm"
    license = "ODbL 1.0 — © OpenStreetMap-bidragydere"
    homepage = "https://www.openstreetmap.org/copyright"

    def __init__(self, curated_dir: Path = PLACENAME_SUFFIXES_DIR) -> None:
        self.curated_dir = curated_dir

    def fetch(self, raw_dir: Path, refresh: bool = False) -> Path:
        raw_dir.mkdir(parents=True, exist_ok=True)
        target = raw_dir / f"{self.name}.json"
        if target.exists() and not refresh:
            return target
        errors: list[str] = []
        with client() as http:
            for url in OVERPASS_URLS:
                try:
                    response = request(http, "POST", url, data={"data": QUERY})
                    target.write_bytes(response.content)
                    return target
                except (RuntimeError, httpx.HTTPError) as error:
                    errors.append(f"{url}: {error}")
        raise RuntimeError("Overpass did not respond:\n  " + "\n  ".join(errors))

    def parse(self, raw_path: Path) -> Iterator[Site]:
        payload = json.loads(raw_path.read_text(encoding="utf-8"))
        for element in payload.get("elements", []):
            tags = element.get("tags", {})
            name = tags.get("name")
            center = element.get("center") or element
            lon, lat = center.get("lon"), center.get("lat")
            if not name or lon is None or lat is None:
                continue
            if tags.get("place") not in PLACE_RANKS:
                continue
            suffix = classify(name, self.curated_dir)
            source_id = f"{element['type']}/{element['id']}"
            yield Site(
                id=f"{self.name}:{source_id}",
                source=self.name,
                source_id=source_id,
                site_type=SiteType.BYNAVN,
                name=name,
                description=suffix.gloss if suffix else None,
                lon=lon,
                lat=lat,
                period=suffix.period if suffix else Site.model_fields["period"].default,
                period_raw=suffix.family_label if suffix else None,
                year_from=suffix.year_from if suffix else None,
                year_to=suffix.year_to if suffix else None,
                license=self.license,
                url=f"https://www.openstreetmap.org/{element['type']}/{element['id']}",
                extra={
                    "suffix": suffix.suffix if suffix else None,
                    "suffix_family": suffix.family if suffix else None,
                    "suffix_label": suffix.family_label if suffix else None,
                    "horizon": suffix.horizon if suffix else None,
                    "confidence": suffix.confidence if suffix else None,
                    "gloss": suffix.gloss if suffix else None,
                    "place_rank": tags.get("place"),
                    "population": _population(tags),
                },
            )


register(Bynavne())
