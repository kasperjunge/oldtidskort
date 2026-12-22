"""Integrity checks and summary counts for the research dataset."""

from __future__ import annotations

from collections.abc import Iterable

from ..models import LocationRole
from .dataset import ResearchDataset


def validate_foreign_keys(dataset: ResearchDataset) -> None:
    """Raise `ValueError` on duplicate primary keys or dangling foreign keys."""
    stone_ids = {stone.stone_id for stone in dataset.stones}
    observation_ids = {
        observation.observation_id for observation in dataset.registered_observations
    }
    location_ids = {location.location_id for location in dataset.locations}
    source_ids = {source.source_id for source in dataset.sources}
    if len(stone_ids) != len(dataset.stones):
        raise ValueError("duplicate stone_id")
    if len(observation_ids) != len(dataset.registered_observations):
        raise ValueError("duplicate observation_id")
    _require_members((link.stone_id for link in dataset.identity_links), stone_ids, "stone_id")
    _require_members(
        (link.observation_id for link in dataset.identity_links), observation_ids, "observation_id"
    )
    _require_members((location.stone_id for location in dataset.locations), stone_ids, "stone_id")
    _require_members((item.location_id for item in dataset.evidence), location_ids, "location_id")
    _require_members((item.source_id for item in dataset.evidence), source_ids, "source_id")


def _require_members(values: Iterable[str], allowed: set[str], field: str) -> None:
    missing = sorted(set(values) - allowed)
    if missing:
        raise ValueError(f"unknown {field}: {missing}")


def dataset_counts(dataset: ResearchDataset) -> dict[str, int]:
    """Row counts per table plus coordinate coverage for findspots and current locations."""
    return {
        "stones": len(dataset.stones),
        "registered_observations": len(dataset.registered_observations),
        "identity_links": len(dataset.identity_links),
        "locations": len(dataset.locations),
        "evidence": len(dataset.evidence),
        "findspots_with_coordinates": sum(
            location.role is LocationRole.FINDSPOT and location.lon is not None
            for location in dataset.locations
        ),
        "current_with_coordinates": sum(
            location.role is LocationRole.CURRENT and location.lon is not None
            for location in dataset.locations
        ),
    }
