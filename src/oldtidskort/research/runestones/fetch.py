"""Download the raw inputs: Wikidata (SPARQL) and Samnordisk runtextdatabas (Runor)."""

from __future__ import annotations

import concurrent.futures
import json
from pathlib import Path
from typing import Any

from ...core.http import client, request
from ...core.wikidata import SPARQL_URL

RESEARCH_QUERY = """
SELECT ?item ?itemLabel ?coord ?catalog ?fortidsminderId ?runorId
       ?discovery ?discoveryLabel ?discoveryCoord
       ?location ?locationLabel ?locationCoord
       ?collection ?collectionLabel ?collectionCoord WHERE {
  ?item wdt:P31 wd:Q24566025 ; wdt:P17 wd:Q35 .
  OPTIONAL { ?item wdt:P625 ?coord . }
  OPTIONAL { ?item wdt:P1261 ?catalog . }
  OPTIONAL { ?item wdt:P3596 ?fortidsminderId . }
  OPTIONAL { ?item wdt:P1260 ?runorId . }
  OPTIONAL {
    ?item wdt:P189 ?discovery .
    OPTIONAL { ?discovery wdt:P625 ?discoveryCoord . }
  }
  OPTIONAL {
    ?item wdt:P276 ?location .
    OPTIONAL { ?location wdt:P625 ?locationCoord . }
  }
  OPTIONAL {
    ?item wdt:P195 ?collection .
    OPTIONAL { ?collection wdt:P625 ?collectionCoord . }
  }
  SERVICE wikibase:label { bd:serviceParam wikibase:language "da,en" . }
}
"""

RUNOR_API = "http://runor.nordiska.uu.se/rest"
RUNOR_EDITION = "2020"


def fetch(raw_path: Path, refresh: bool = False) -> Path:
    """Download the Wikidata research query result to `raw_path` (cached)."""
    if raw_path.exists() and not refresh:
        return raw_path
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    with client() as http:
        response = request(
            http,
            "GET",
            SPARQL_URL,
            params={"query": RESEARCH_QUERY, "format": "json"},
            headers={"Accept": "application/sparql-results+json"},
        )
    raw_path.write_bytes(response.content)
    return raw_path


def fetch_runor(raw_path: Path, refresh: bool = False) -> Path:
    """Fetch every Danish DR record and keep only the object type runestone (cached)."""
    if raw_path.exists() and not refresh:
        return raw_path
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    with client() as http:
        response = request(
            http,
            "GET",
            f"{RUNOR_API}/search",
            params={
                "edition_id": RUNOR_EDITION,
                "matching_text": "DR",
                "search_field": "SIGNUM",
            },
        )
    index = {
        item["inscription_id"]: item
        for item in response.json()
        if item.get("signum1") == "DR"
        and item.get("provenance", {}).get("country", {}).get("country_code") == "DK"
    }

    def fetch_one(item: dict[str, Any]) -> dict[str, Any]:
        with client() as http:
            record: dict[str, Any] = request(
                http,
                "GET",
                f"{RUNOR_API}/inscriptions/{item['inscription_id']}",
                params={"edition_id": RUNOR_EDITION},
            ).json()
            return record

    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        records = list(pool.map(fetch_one, index.values()))
    runestones = [
        record
        for record in records
        if any(item.get("artefact") == "runsten" for item in record.get("artefacts", []))
    ]
    raw_path.write_text(
        json.dumps({"edition": RUNOR_EDITION, "records": runestones}, ensure_ascii=False),
        encoding="utf-8",
    )
    return raw_path
