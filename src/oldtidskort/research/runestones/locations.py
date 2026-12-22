"""Builders for location assessments and their evidence.

Every assessment carries a Danish `rationale` and every evidence row a Danish
`source_statement`/`interpretation`: those texts are published data, so they
stay in Danish.
"""

from __future__ import annotations

from typing import Any

from ...core.wikidata import binding_value, parse_point
from ..models import (
    Confidence,
    CoordinateMethod,
    EvidenceRecord,
    LocationAssessment,
    LocationRole,
    ReviewStatus,
    StoneRecord,
)


def unknown_location(location_id: str, stone_id: str, role: LocationRole) -> LocationAssessment:
    return LocationAssessment(
        location_id=location_id,
        stone_id=stone_id,
        role=role,
        coordinate_method=CoordinateMethod.UNKNOWN,
        confidence=Confidence.UNKNOWN,
        is_estimate=False,
        rationale=f"Den maskinelt undersøgte Wikidata-post har ingen oplysning om {role.value}.",
        review_status=ReviewStatus.NEEDS_REVIEW,
    )


def append_unknown_original(stone_id: str, locations: list[LocationAssessment]) -> None:
    """No examined source documents the original location yet: record that explicitly."""
    locations.append(
        LocationAssessment(
            location_id=f"{stone_id}:original",
            stone_id=stone_id,
            role=LocationRole.ORIGINAL,
            coordinate_method=CoordinateMethod.UNKNOWN,
            confidence=Confidence.UNKNOWN,
            is_estimate=False,
            rationale=(
                "Ingen undersøgt kilde dokumenterer endnu stenens oprindelige opstillingssted. "
                "Fundsted og oprindeligt opstillingssted må ikke sidestilles."
            ),
            review_status=ReviewStatus.NEEDS_REVIEW,
        )
    )


def append_findspot(
    stone_id: str,
    rows: list[dict[str, Any]],
    source_id: str,
    locations: list[LocationAssessment],
    evidence: list[EvidenceRecord],
) -> None:
    """Findspot from Wikidata P189 (location of discovery)."""
    row = next((candidate for candidate in rows if binding_value(candidate, "discovery")), None)
    location_id = f"{stone_id}:findspot"
    if row is None:
        locations.append(unknown_location(location_id, stone_id, LocationRole.FINDSPOT))
        return
    coords = parse_point(binding_value(row, "discoveryCoord"))
    label = binding_value(row, "discoveryLabel") or None
    if coords is None:
        locations.append(
            LocationAssessment(
                location_id=location_id,
                stone_id=stone_id,
                role=LocationRole.FINDSPOT,
                label=label,
                coordinate_method=CoordinateMethod.UNKNOWN,
                confidence=Confidence.UNKNOWN,
                is_estimate=False,
                rationale="Wikidata angiver et fundsted med P189, men stedet mangler koordinater.",
                review_status=ReviewStatus.NEEDS_REVIEW,
            )
        )
    else:
        locations.append(
            LocationAssessment(
                location_id=location_id,
                stone_id=stone_id,
                role=LocationRole.FINDSPOT,
                label=label,
                lon=coords[0],
                lat=coords[1],
                coordinate_method=CoordinateMethod.RELATED_PLACE_COORDINATE,
                uncertainty_m=5000,
                confidence=Confidence.MEDIUM,
                is_estimate=True,
                rationale=(
                    "Wikidata P189 navngiver fundstedet; punktet er P625-koordinatet for det "
                    "relaterede sted og ikke nødvendigvis det præcise fundpunkt. 5 km er en "
                    "konservativ standardusikkerhed indtil individuel kontrol."
                ),
                review_status=ReviewStatus.NEEDS_REVIEW,
            )
        )
    discovery = label or binding_value(row, "discovery")
    evidence.append(
        EvidenceRecord(
            evidence_id=f"{location_id}:wikidata-p189",
            location_id=location_id,
            source_id=source_id,
            source_property="P189",
            source_statement=f"Wikidata angiver location of discovery: {discovery}",
            interpretation="Udsagnet støtter fundsted, men ikke oprindeligt opstillingssted.",
        )
    )


def append_current(
    stone_id: str,
    rows: list[dict[str, Any]],
    source_id: str,
    locations: list[LocationAssessment],
    evidence: list[EvidenceRecord],
) -> None:
    """Current location from Wikidata P625 on the stone itself (provisional)."""
    row = next((candidate for candidate in rows if binding_value(candidate, "coord")), None)
    location_id = f"{stone_id}:current"
    coords = parse_point(binding_value(row, "coord")) if row is not None else None
    if row is None or coords is None:
        locations.append(unknown_location(location_id, stone_id, LocationRole.CURRENT))
        return
    place_label = (
        binding_value(row, "locationLabel") or binding_value(row, "collectionLabel") or None
    )
    locations.append(
        LocationAssessment(
            location_id=location_id,
            stone_id=stone_id,
            role=LocationRole.CURRENT,
            label=place_label,
            lon=coords[0],
            lat=coords[1],
            coordinate_method=CoordinateMethod.SOURCE_COORDINATE,
            uncertainty_m=100,
            confidence=Confidence.MEDIUM,
            is_estimate=False,
            rationale=(
                "Koordinatet er Wikidata P625 på selve stenen. Det behandles foreløbigt som "
                "nuværende placering, fordi Wikidata ikke angiver koordinatets historiske rolle. "
                "Klassifikationen kræver individuel kontrol; 100 m er en foreløbig usikkerhed."
            ),
            review_status=ReviewStatus.NEEDS_REVIEW,
        )
    )
    evidence.append(
        EvidenceRecord(
            evidence_id=f"{location_id}:wikidata-p625",
            location_id=location_id,
            source_id=source_id,
            source_property="P625",
            source_statement=f"Wikidata angiver P625: {coords[1]}, {coords[0]}.",
            interpretation="Foreløbigt klassificeret som nuværende placering, ikke som fundsted.",
        )
    )


def append_runor_locations(
    stone: StoneRecord,
    record: dict[str, Any],
    source_id: str,
    locations: list[LocationAssessment],
    evidence: list[EvidenceRecord],
) -> None:
    """Earliest known, original and current locations from a Runor record."""
    position = record.get("position") or {}
    earliest = (position.get("oldest_known") or {}).get("coordinates")
    provenance = record.get("provenance") or {}
    place = (provenance.get("place") or {}).get("place")
    original = record.get("original_location") or {}
    earliest_id = f"{stone.stone_id}:earliest:runor"
    if earliest:
        locations.append(
            LocationAssessment(
                location_id=earliest_id,
                stone_id=stone.stone_id,
                role=LocationRole.EARLIEST_KNOWN,
                label=place,
                lon=earliest[0],
                lat=earliest[1],
                coordinate_method=CoordinateMethod.SOURCE_COORDINATE,
                confidence=Confidence.HIGH,
                is_estimate=False,
                rationale=(
                    "Samnordisk runtextdatabas angiver dette som ældst belagte koordinat. "
                    "Det er ikke automatisk identisk med fundsted eller oprindelig opstilling."
                ),
                review_status=ReviewStatus.REVIEWED,
            )
        )
        evidence.append(
            EvidenceRecord(
                evidence_id=f"{earliest_id}:position-oldest-known",
                location_id=earliest_id,
                source_id=source_id,
                source_property="position.oldest_known",
                source_statement=(
                    f"Ældst belagte koordinat: {earliest[1]}, {earliest[0]}; sted {place}."
                ),
                interpretation="Publiceres som ældst kendte sted, uden stærkere historisk påstand.",
            )
        )
        if original.get("original") is True:
            original_id = f"{stone.stone_id}:original:runor"
            locations.append(
                LocationAssessment(
                    location_id=original_id,
                    stone_id=stone.stone_id,
                    role=LocationRole.ORIGINAL,
                    label=place,
                    lon=earliest[0],
                    lat=earliest[1],
                    coordinate_method=CoordinateMethod.SOURCE_COORDINATE,
                    confidence=Confidence.HIGH,
                    is_estimate=False,
                    rationale=(
                        "Kilden markerer original_location.original=true; det ældst belagte "
                        "koordinat bruges derfor også som dokumenteret oprindelig placering."
                    ),
                    review_status=ReviewStatus.REVIEWED,
                )
            )
            evidence.append(
                EvidenceRecord(
                    evidence_id=f"{original_id}:original-true",
                    location_id=original_id,
                    source_id=source_id,
                    source_property="original_location.original",
                    source_statement=(
                        "Samnordisk runtextdatabas markerer, at stenen står oprindeligt."
                    ),
                    interpretation=(
                        "Ældst kendte koordinat klassificeres også som oprindeligt sted."
                    ),
                )
            )

    current = (position.get("current") or {}).get("coordinates")
    current_id = f"{stone.stone_id}:current:runor"
    placement = record.get("placement")
    if current:
        locations.append(
            LocationAssessment(
                location_id=current_id,
                stone_id=stone.stone_id,
                role=LocationRole.CURRENT,
                label=placement,
                lon=current[0],
                lat=current[1],
                coordinate_method=CoordinateMethod.SOURCE_COORDINATE,
                confidence=Confidence.HIGH,
                is_estimate=False,
                rationale="Samnordisk runtextdatabas angiver et særskilt current-koordinat.",
                review_status=ReviewStatus.REVIEWED,
            )
        )
        evidence.append(
            EvidenceRecord(
                evidence_id=f"{current_id}:position-current",
                location_id=current_id,
                source_id=source_id,
                source_property="position.current",
                source_statement=(
                    f"Nuværende koordinat: {current[1]}, {current[0]}; placering {placement}."
                ),
                interpretation="Publiceres som nuværende placering.",
            )
        )
    elif placement:
        locations.append(
            LocationAssessment(
                location_id=current_id,
                stone_id=stone.stone_id,
                role=LocationRole.CURRENT,
                label=placement,
                coordinate_method=CoordinateMethod.UNKNOWN,
                confidence=Confidence.UNKNOWN,
                is_estimate=False,
                rationale=(
                    "Kilden navngiver den nuværende placering, men leverer ikke et særskilt "
                    "current-koordinat. Teksten bevares uden at opfinde et punkt."
                ),
                review_status=ReviewStatus.NEEDS_REVIEW,
            )
        )
