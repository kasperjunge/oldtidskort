"""The in-memory research dataset and its table layout."""

from __future__ import annotations

from dataclasses import dataclass

from ..models import (
    EvidenceRecord,
    IdentityLink,
    LocationAssessment,
    RegisteredObservation,
    SourceRecord,
    StoneRecord,
)

#: Table names, in the order they are written. Each becomes `<name>.csv`.
TABLES = (
    "stones",
    "registered_observations",
    "identity_links",
    "locations",
    "evidence",
    "sources",
)


@dataclass
class ResearchDataset:
    stones: list[StoneRecord]
    registered_observations: list[RegisteredObservation]
    identity_links: list[IdentityLink]
    locations: list[LocationAssessment]
    evidence: list[EvidenceRecord]
    sources: list[SourceRecord]
