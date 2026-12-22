"""Assemble the research dataset from Wikidata, Runor and Fund og Fortidsminder."""

from __future__ import annotations

import json
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from ...core.wikidata import binding_value, catalog_key, entity_id
from ..models import (
    Confidence,
    CoordinateMethod,
    EvidenceRecord,
    IdentityLink,
    LocationAssessment,
    LocationRole,
    RegisteredObservation,
    ReviewStatus,
    SourceRecord,
    StoneRecord,
)
from .dataset import ResearchDataset
from .fetch import RUNOR_EDITION
from .locations import (
    append_current,
    append_findspot,
    append_runor_locations,
    append_unknown_original,
)


def build_dataset(
    raw_path: Path,
    fortidsminder_path: Path | None = None,
    runor_path: Path | None = None,
    accessed_at: str | None = None,
) -> ResearchDataset:
    """Build the dataset from the Wikidata result plus optional Runor/Fortidsminder files."""
    payload = json.loads(raw_path.read_text(encoding="utf-8"))
    rows_by_item: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in payload.get("results", {}).get("bindings", []):
        rows_by_item[entity_id(binding_value(row, "item"))].append(row)

    stones: list[StoneRecord] = []
    registered_observations: list[RegisteredObservation] = []
    identity_links: list[IdentityLink] = []
    locations: list[LocationAssessment] = []
    evidence: list[EvidenceRecord] = []
    sources: list[SourceRecord] = []
    fortidsminder_links: dict[str, set[str]] = defaultdict(set)
    accessed = accessed_at or datetime.now(tz=UTC).date().isoformat()

    for qid, rows in sorted(rows_by_item.items()):
        row = rows[0]
        stone_id = catalog_key(binding_value(row, "catalog")) or qid
        source_id = f"wikidata:{qid}"
        sources.append(
            SourceRecord(
                source_id=source_id,
                title=f"Wikidata-entitet {qid}",
                publisher="Wikimedia Foundation / Wikidata-bidragydere",
                url=f"https://www.wikidata.org/wiki/Special:EntityData/{qid}.json",
                license="CC0 1.0",
                accessed_at=accessed,
            )
        )
        stones.append(
            StoneRecord(
                stone_id=stone_id,
                dr_number=binding_value(row, "catalog") or None,
                wikidata_id=qid,
                runor_id=runor_uuid(binding_value(row, "runorId")) or None,
                name=binding_value(row, "itemLabel") or qid,
                record_note=(
                    "Maskinelt importeret fra Wikidata. Posten er med, fordi P31 er Q24566025 "
                    "og P17 er Danmark; den er ikke individuelt fagligt efterprøvet endnu."
                ),
            )
        )
        append_unknown_original(stone_id, locations)
        append_findspot(stone_id, rows, source_id, locations, evidence)
        append_current(stone_id, rows, source_id, locations, evidence)

    if runor_path is not None:
        _merge_runor(
            runor_path,
            accessed,
            stones,
            fortidsminder_links,
            locations,
            evidence,
            sources,
        )

    if fortidsminder_path is not None:
        for qid, rows in rows_by_item.items():
            stone_id = catalog_key(binding_value(rows[0], "catalog")) or qid
            for row in rows:
                if fortidsminder_id := binding_value(row, "fortidsminderId"):
                    fortidsminder_links[fortidsminder_id].add(stone_id)
        _append_fortidsminder(
            fortidsminder_path,
            accessed,
            fortidsminder_links,
            registered_observations,
            identity_links,
            locations,
            evidence,
            sources,
        )

    return ResearchDataset(
        stones, registered_observations, identity_links, locations, evidence, sources
    )


def runor_uuid(value: str) -> str:
    """The inscription UUID at the end of a Runor URI (Wikidata P1260)."""
    return value.rstrip("/").rsplit("/", 1)[-1] if value else ""


def _period(record: dict[str, Any]) -> str:
    value = (record.get("period") or {}).get("period")
    return "middelalder" if value == "M" else "vikingetid"


def _merge_runor(
    raw_path: Path,
    accessed: str,
    stones: list[StoneRecord],
    fortidsminder_links: dict[str, set[str]],
    locations: list[LocationAssessment],
    evidence: list[EvidenceRecord],
    sources: list[SourceRecord],
) -> None:
    raw_records = json.loads(raw_path.read_text(encoding="utf-8")).get("records", [])
    records = list({record["inscription_id"]: record for record in raw_records}.values())
    catalog_counts: dict[str, int] = defaultdict(int)
    for item in records:
        catalog_counts[catalog_key(f"{item['signum1']} {item['signum2']}")] += 1
    by_runor_id = {stone.runor_id: stone for stone in stones if stone.runor_id}
    by_catalog = {catalog_key(stone.dr_number): stone for stone in stones if stone.dr_number}
    for record in records:
        runor_id = record["inscription_id"]
        dr_number = f"{record['signum1']} {record['signum2']}"
        record_key = catalog_key(dr_number)
        stone = by_runor_id.get(runor_id)
        if stone is None and catalog_counts[record_key] == 1:
            stone = by_catalog.get(record_key)
        place = (record.get("provenance", {}).get("place") or {}).get("place")
        if stone is None:
            stone_id = (
                f"{record_key}:{runor_id[:8]}" if catalog_counts[record_key] > 1 else record_key
            )
            stone = StoneRecord(
                stone_id=stone_id,
                dr_number=dr_number,
                runor_id=runor_id,
                name=f"{place or dr_number}-stenen",
                period=_period(record),
                survival_status="extant" if record.get("extant") else "lost",
                record_note=(
                    f"Importeret fra Samnordisk runtextdatabas, udgave {RUNOR_EDITION}; "
                    "genstandstype runsten og proveniensland Danmark."
                ),
            )
            stones.append(stone)
        else:
            stone.runor_id = runor_id
            stone.period = _period(record)
            stone.survival_status = "extant" if record.get("extant") else "lost"
            stone.record_note += (
                f" Matchet med Samnordisk runtextdatabas via "
                f"{'P1260/UUID' if by_runor_id.get(runor_id) else 'DR-nummer'}."
            )

        source_id = f"runor:{runor_id}"
        sources.append(
            SourceRecord(
                source_id=source_id,
                title=f"Samnordisk runtextdatabas: {dr_number}",
                publisher="Uppsala universitet / Riksantikvarieämbetet",
                url=record["uri"],
                license="CC0 metadata via K-samsök",
                accessed_at=accessed,
            )
        )
        for heritage_register in record.get("her_identifiers", []):
            if heritage_register.get("country", {}).get("country_code") != "DK":
                continue
            for identifier in heritage_register.get("identifiers", []):
                if identifier.get("key") == "locality" and identifier.get("value"):
                    fortidsminder_links[str(identifier["value"])].add(stone.stone_id)
        append_runor_locations(stone, record, source_id, locations, evidence)


def _append_fortidsminder(
    raw_path: Path,
    accessed: str,
    fortidsminder_links: dict[str, set[str]],
    observations: list[RegisteredObservation],
    identity_links: list[IdentityLink],
    locations: list[LocationAssessment],
    evidence: list[EvidenceRecord],
    sources: list[SourceRecord],
) -> None:
    """Register runestone localities from the Fund og Fortidsminder raw WFS dump."""
    payload = json.loads(raw_path.read_text(encoding="utf-8"))
    for feature in payload.get("features", []):
        props = feature.get("properties") or {}
        system_id = str(props["systemnr"])
        feature_type = str(props.get("anlaegstype", ""))
        if feature_type.casefold() != "runesten" and system_id not in fortidsminder_links:
            continue
        source_id = f"fortidsminder:{system_id}"
        source_url = f"https://www.kulturarv.dk/fundogfortidsminder/Lokalitet/{system_id}/"
        sources.append(
            SourceRecord(
                source_id=source_id,
                title=f"Fund og Fortidsminder, lokalitet {system_id}",
                publisher="Slots- og Kulturstyrelsen",
                url=source_url,
                license="Offentlige data; kreditering påkrævet",
                accessed_at=accessed,
            )
        )
        coords = feature["geometry"]["coordinates"][:2]
        observation_id = f"fortidsminder:{system_id}"
        label = f"Stednr. {props.get('stednr')}, lokalnr. {props.get('loknr')}"
        observation = RegisteredObservation(
            observation_id=observation_id,
            source_id=source_id,
            source_record_id=system_id,
            feature_type=feature_type,
            label=label,
            lon=coords[0],
            lat=coords[1],
            source_statement=(
                f"Anlægstype {feature_type}; systemnr {system_id}; stednr {props.get('stednr')}; "
                f"loknr {props.get('loknr')}; koordinat {coords[1]}, {coords[0]}."
            ),
            interpretation=(
                "Autoritativ registerobservation. En lokalitet kan beskrive flere sten eller "
                "en historisk fase og er derfor ikke automatisk en stenidentitet."
            ),
            review_status=ReviewStatus.NEEDS_REVIEW,
        )
        observations.append(observation)
        for stone_id in sorted(fortidsminder_links.get(system_id, set())):
            identity_links.append(
                IdentityLink(
                    link_id=f"{stone_id}:{observation_id}",
                    stone_id=stone_id,
                    observation_id=observation_id,
                    method="authoritative_external_identifier",
                    confidence=Confidence.HIGH,
                    rationale=(
                        "Wikidata P3596 eller Samnordisk runtextdatabases danske HER-lokalitets-ID "
                        "peger eksplicit på dette systemnummer i Fund og Fortidsminder."
                    ),
                )
            )
            location_id = f"{stone_id}:registered:{system_id}"
            locations.append(
                LocationAssessment(
                    location_id=location_id,
                    stone_id=stone_id,
                    role=LocationRole.REGISTERED,
                    label=label,
                    lon=coords[0],
                    lat=coords[1],
                    coordinate_method=CoordinateMethod.SOURCE_COORDINATE,
                    uncertainty_m=25,
                    confidence=Confidence.HIGH,
                    is_estimate=False,
                    rationale=(
                        "Direkte punktkoordinat fra Fund og Fortidsminders WFS. Punktet "
                        "dokumenterer registerets lokalitet, men klassificeres ikke automatisk "
                        "som fundsted, oprindeligt opstillingssted eller nuværende placering."
                    ),
                    review_status=ReviewStatus.NEEDS_REVIEW,
                )
            )
            evidence.append(
                EvidenceRecord(
                    evidence_id=f"{location_id}:wfs",
                    location_id=location_id,
                    source_id=source_id,
                    source_property="WFS geometry + systemnr/stednr/loknr",
                    source_statement=observation.source_statement,
                    interpretation=(
                        "Autoritativ registerposition. Den historiske rolle afgøres først efter "
                        "gennemgang af lokalitetens beskrivelse og undersøgelseshistorie."
                    ),
                )
            )
