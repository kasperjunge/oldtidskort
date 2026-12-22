"""Helpers for Wikidata SPARQL results and runestone catalogue numbers.

Shared by the simple `runesten` map source and the runestone research build.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

SPARQL_URL = "https://query.wikidata.org/sparql"


def parse_point(wkt: str) -> tuple[float, float] | None:
    """Parse Wikidata's ``'Point(9.419 55.756)'`` (longitude first)."""
    if not wkt.startswith("Point("):
        return None
    lon, _, lat = wkt[len("Point(") : -1].partition(" ")
    try:
        return float(lon), float(lat)
    except ValueError:
        return None


def catalog_key(value: object) -> str:
    """Normalise e.g. ``DR 42`` and ``dr42`` to one key (``DR42``)."""
    return "".join(character for character in str(value or "").upper() if character.isalnum())


def binding_value(row: Mapping[str, Any], key: str) -> str:
    """The string value of one SPARQL JSON binding, or ``""`` when unbound."""
    return str(row.get(key, {}).get("value", ""))


def entity_id(uri: str) -> str:
    """``http://www.wikidata.org/entity/Q42`` -> ``Q42``."""
    return uri.rsplit("/", 1)[-1]
