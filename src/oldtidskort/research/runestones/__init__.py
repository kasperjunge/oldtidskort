"""Documented runestone research: Wikidata + Runor + Fund og Fortidsminder.

The dataset distinguishes a stone's original location, findspot, current
location, earliest known location and registered location, each with explicit
provenance. Built by `oldtidskort build runestones`, which writes the CSV
tables to `data/derived/runestones/` and the map layer to
`data/processed/runesten_lokationer.geojson`.
"""

from .build import build_dataset, runor_uuid
from .dataset import TABLES, ResearchDataset
from .fetch import RESEARCH_QUERY, RUNOR_API, RUNOR_EDITION, fetch, fetch_runor
from .io import MAP_LICENSE, write_dataset, write_location_geojson
from .validate import dataset_counts, validate_foreign_keys

__all__ = [
    "MAP_LICENSE",
    "RESEARCH_QUERY",
    "RUNOR_API",
    "RUNOR_EDITION",
    "TABLES",
    "ResearchDataset",
    "build_dataset",
    "dataset_counts",
    "fetch",
    "fetch_runor",
    "runor_uuid",
    "validate_foreign_keys",
    "write_dataset",
    "write_location_geojson",
]
