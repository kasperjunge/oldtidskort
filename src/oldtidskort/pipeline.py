"""Runs sources end-to-end: fetch -> parse -> validate -> write dataset."""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from pathlib import Path

from .core.geo import in_denmark
from .core.io import write_dataset
from .core.models import Site
from .paths import PROCESSED_DIR, RAW_DIR, RUNESTONES_DIR
from .research.runestones import (
    build_dataset,
    dataset_counts,
    fetch,
    fetch_runor,
    validate_foreign_keys,
    write_location_geojson,
)
from .research.runestones import write_dataset as write_research_dataset
from .sources import REGISTRY

#: Name of the runestone research build target (not a registry source).
RUNESTONES = "runestones"
#: The map layer written by the runestone research build.
RUNESTONE_LAYER = "runesten_lokationer.geojson"
#: Raw files used by the runestone research build, relative to the raw dir.
RUNESTONE_WIKIDATA_RAW = "runestone_research.json"
RUNESTONE_RUNOR_RAW = "runor_api_2020.json"
#: The registry source whose raw dump the runestone research build reads.
FORTIDSMINDER_SOURCE = "fund_og_fortidsminder"

__all__ = [
    "RUNESTONES",
    "RUNESTONE_LAYER",
    "BuildReport",
    "RunestoneReport",
    "build",
    "build_all",
    "build_runestones",
    "build_targets",
    "validate",
]


@dataclass
class BuildReport:
    source: str
    kept: int = 0
    dropped_duplicate: int = 0
    dropped_outside_dk: int = 0
    paths: list[Path] = field(default_factory=list)

    def summary(self) -> str:
        return (
            f"{self.source}: {self.kept} points "
            f"(dropped {self.dropped_duplicate} duplicates, "
            f"{self.dropped_outside_dk} outside Denmark)"
        )


@dataclass
class RunestoneReport:
    counts: dict[str, int]
    map_features: int
    paths: list[Path] = field(default_factory=list)

    def summary(self) -> str:
        details = ", ".join(f"{key}: {value}" for key, value in self.counts.items())
        return f"{RUNESTONES}: {self.map_features} documented map locations ({details})"


def build_targets() -> list[str]:
    """Everything `oldtidskort build` accepts besides 'all'."""
    return [*REGISTRY, RUNESTONES]


def validate(sites: Iterable[Site], report: BuildReport | None = None) -> Iterator[Site]:
    """Drop duplicates and points outside Denmark."""
    seen: set[str] = set()
    for site in sites:
        if site.id in seen:
            if report:
                report.dropped_duplicate += 1
            continue
        if not in_denmark(site.lon, site.lat):
            if report:
                report.dropped_outside_dk += 1
            continue
        seen.add(site.id)
        if report:
            report.kept += 1
        yield site


def build(
    source_name: str,
    raw_dir: Path = RAW_DIR,
    out_dir: Path = PROCESSED_DIR,
    refresh: bool = False,
) -> BuildReport:
    """Build one registry source into `<out_dir>/<source>.geojson` and `.parquet`."""
    source = REGISTRY[source_name]
    report = BuildReport(source=source_name)
    raw_path = source.fetch(raw_dir, refresh=refresh)
    sites = list(validate(source.parse(raw_path), report))
    if not sites:
        raise ValueError(f"{source_name} yielded no valid points; existing output is kept")
    report.paths = write_dataset(sites, source_name, out_dir)
    return report


def build_all(
    raw_dir: Path = RAW_DIR, out_dir: Path = PROCESSED_DIR, refresh: bool = False
) -> tuple[list[BuildReport], list[Path]]:
    """Build every registry source plus a combined `alle_lokaliteter` dataset."""
    reports = [build(name, raw_dir, out_dir, refresh=refresh) for name in REGISTRY]
    combined: list[Site] = []
    for source in REGISTRY.values():
        combined.extend(validate(source.parse(source.fetch(raw_dir))))
    paths = write_dataset(combined, "alle_lokaliteter", out_dir)
    return reports, paths


def build_runestones(
    raw_dir: Path = RAW_DIR,
    out_dir: Path = PROCESSED_DIR,
    derived_dir: Path = RUNESTONES_DIR,
    refresh: bool = False,
) -> RunestoneReport:
    """Build the documented runestone research dataset.

    Reads Wikidata and Runor (downloaded on demand, cached in `raw_dir`) and the
    raw Fund og Fortidsminder dump (fetched if missing; refreshed only by its own
    build). Writes the CSV tables to `derived_dir` and the map layer to
    `<out_dir>/runesten_lokationer.geojson`.
    """
    wikidata_path = fetch(raw_dir / RUNESTONE_WIKIDATA_RAW, refresh=refresh)
    runor_path = fetch_runor(raw_dir / RUNESTONE_RUNOR_RAW, refresh=refresh)
    fortidsminder_path = REGISTRY[FORTIDSMINDER_SOURCE].fetch(raw_dir)
    dataset = build_dataset(wikidata_path, fortidsminder_path, runor_path)
    validate_foreign_keys(dataset)
    write_research_dataset(dataset, derived_dir)
    geojson = out_dir / RUNESTONE_LAYER
    map_features = write_location_geojson(dataset, geojson)
    return RunestoneReport(
        counts=dataset_counts(dataset), map_features=map_features, paths=[derived_dir, geojson]
    )
