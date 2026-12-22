"""Write the research dataset: CSV tables and the map layer GeoJSON."""

from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

from ..models import EvidenceRecord, LocationAssessment, LocationRole
from .dataset import TABLES, ResearchDataset

#: Shown as the licence of every map feature (Danish: it is published data).
MAP_LICENSE = "Se de enkelte kilder og data/derived/runestones/sources.csv"

_REVIEW_PRIORITY = {"reviewed": 2, "needs_review": 1, "imported": 0}


def write_dataset(dataset: ResearchDataset, destination: Path) -> None:
    """Write one CSV per table in `TABLES` to `destination` (empty tables are skipped)."""
    destination.mkdir(parents=True, exist_ok=True)
    for name in TABLES:
        records = getattr(dataset, name)
        rows = [record.model_dump(mode="json") for record in records]
        if not rows:
            continue
        with (destination / f"{name}.csv").open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)


def write_location_geojson(dataset: ResearchDataset, target: Path) -> int:
    """Write documented/flagged location assessments as a standalone map layer.

    Per stone and role the best-reviewed assessment with coordinates is kept;
    registered (unclassified) locations are left out. Returns the feature count.
    """
    stones = {stone.stone_id: stone for stone in dataset.stones}
    source_by_id = {source.source_id: source for source in dataset.sources}
    evidence_by_location: dict[str, list[EvidenceRecord]] = defaultdict(list)
    for item in dataset.evidence:
        evidence_by_location[item.location_id].append(item)

    selected: dict[tuple[str, LocationRole], LocationAssessment] = {}
    for location in dataset.locations:
        if location.lon is None or location.role is LocationRole.REGISTERED:
            continue
        key = (location.stone_id, location.role)
        previous = selected.get(key)
        if (
            previous is None
            or _REVIEW_PRIORITY[location.review_status] > _REVIEW_PRIORITY[previous.review_status]
        ):
            selected[key] = location

    features: list[dict[str, Any]] = []
    for location in sorted(selected.values(), key=lambda item: item.location_id):
        stone = stones[location.stone_id]
        source_links = [
            {
                "title": source_by_id[item.source_id].title,
                "url": str(source_by_id[item.source_id].url),
                "property": item.source_property,
                "statement": item.source_statement,
                "interpretation": item.interpretation,
            }
            for item in evidence_by_location[location.location_id]
        ]
        features.append(
            {
                "type": "Feature",
                "geometry": {"type": "Point", "coordinates": [location.lon, location.lat]},
                "properties": {
                    "id": location.location_id,
                    "source": "runestone_research",
                    "source_id": stone.stone_id,
                    "site_type": "runesten",
                    "name": stone.name,
                    "description": location.label,
                    "period": stone.period,
                    "period_raw": None,
                    "municipality": None,
                    "url": source_links[0]["url"] if source_links else None,
                    "license": MAP_LICENSE,
                    "extra": {
                        "katalognummer": stone.dr_number,
                        "location_role": location.role,
                        "location_label": location.label,
                        "coordinate_method": location.coordinate_method,
                        "confidence": location.confidence,
                        "uncertainty_m": location.uncertainty_m,
                        "is_estimate": location.is_estimate,
                        "rationale": location.rationale,
                        "review_status": location.review_status,
                        "survival_status": stone.survival_status,
                        "evidence": source_links,
                    },
                },
            }
        )
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(
        json.dumps({"type": "FeatureCollection", "features": features}, ensure_ascii=False),
        encoding="utf-8",
    )
    return len(features)
