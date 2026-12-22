"""The runestone research package: public API and dataset invariants."""

import csv
import json

import pytest

from oldtidskort.pipeline import build_runestones
from oldtidskort.research import runestones
from oldtidskort.research.models import LocationRole, ReviewStatus
from oldtidskort.research.runestones import (
    TABLES,
    build_dataset,
    dataset_counts,
    runor_uuid,
    validate_foreign_keys,
    write_dataset,
    write_location_geojson,
)

WIKIDATA = {
    "results": {
        "bindings": [
            {
                "item": {"value": "http://www.wikidata.org/entity/Q1"},
                "itemLabel": {"value": "Sten A"},
                "coord": {"value": "Point(9.4 55.7)"},
                "catalog": {"value": "DR 42"},
                "fortidsminderId": {"value": "100"},
                "discovery": {"value": "http://www.wikidata.org/entity/Q9"},
                "discoveryLabel": {"value": "Jelling"},
                "discoveryCoord": {"value": "Point(9.41 55.75)"},
                "runorId": {"value": "https://runor.example/abc-111/"},
            },
            {
                "item": {"value": "http://www.wikidata.org/entity/Q2"},
                "itemLabel": {"value": "Sten B"},
            },
        ]
    }
}
RUNOR = {
    "records": [
        {
            "inscription_id": "abc-111",
            "signum1": "DR",
            "signum2": "42",
            "uri": "https://runor.example/abc-111",
            "extant": True,
            "provenance": {"place": {"place": "Jelling"}},
            "position": {
                "oldest_known": {"coordinates": [9.42, 55.76]},
                "current": {"coordinates": [9.43, 55.77]},
            },
            "original_location": {"original": True},
            "placement": "Kirkegården",
        },
        {
            "inscription_id": "def-222",
            "signum1": "DR",
            "signum2": "7",
            "uri": "https://runor.example/def-222",
            "period": {"period": "M"},
            "placement": "Museum",
        },
    ]
}
FORTIDSMINDER = {
    "features": [
        {
            "geometry": {"type": "Point", "coordinates": [9.4, 55.7]},
            "properties": {"systemnr": 100, "anlaegstype": "Gravhøj", "stednr": "1", "loknr": 2},
        },
        {
            "geometry": {"type": "Point", "coordinates": [9.7, 55.9]},
            "properties": {"systemnr": 400, "anlaegstype": "Rundhøj"},
        },
    ]
}


@pytest.fixture
def raw(tmp_path):
    raw = tmp_path / "raw"
    raw.mkdir()
    for name, payload in (
        ("runestone_research.json", WIKIDATA),
        ("runor_api_2020.json", RUNOR),
        ("fund_og_fortidsminder.json", FORTIDSMINDER),
    ):
        (raw / name).write_text(json.dumps(payload), encoding="utf-8")
    return raw


def test_public_api_is_reexported():
    for name in runestones.__all__:
        assert hasattr(runestones, name), name


def test_research_dataset_documents_every_location_role(tmp_path, fixture_path):
    raw = tmp_path / "runesten.json"
    payload = json.loads(fixture_path("runesten.json").read_text(encoding="utf-8"))
    payload["results"]["bindings"] = payload["results"]["bindings"][:2]
    raw.write_text(json.dumps(payload), encoding="utf-8")

    dataset = build_dataset(raw, accessed_at="2026-09-07")
    validate_foreign_keys(dataset)

    for stone in dataset.stones:
        roles = {item.role for item in dataset.locations if item.stone_id == stone.stone_id}
        assert roles == {LocationRole.ORIGINAL, LocationRole.FINDSPOT, LocationRole.CURRENT}
    assert all(item.rationale for item in dataset.locations)
    assert all(item.source_statement and item.interpretation for item in dataset.evidence)


def test_fortidsminder_kept_as_unclassified_register_point(tmp_path):
    wikidata = tmp_path / "runesten.json"
    wikidata.write_text('{"results":{"bindings":[]}}', encoding="utf-8")
    fortidsminder = tmp_path / "fortidsminder.json"
    feature = {
        "geometry": {"type": "Point", "coordinates": [10.0, 56.0]},
        "properties": {"anlaegstype": "Runesten", "systemnr": 42, "stednr": "123456", "loknr": 7},
    }
    fortidsminder.write_text(json.dumps({"features": [feature]}), encoding="utf-8")

    dataset = build_dataset(wikidata, fortidsminder, accessed_at="2026-09-07")

    assert len(dataset.registered_observations) == 1
    assert not dataset.identity_links
    assert not [item for item in dataset.locations if item.role is LocationRole.REGISTERED]
    assert "ikke automatisk en stenidentitet" in dataset.registered_observations[0].interpretation


def test_full_build_merges_runor_and_fortidsminder(raw):
    dataset = build_dataset(
        raw / "runestone_research.json",
        raw / "fund_og_fortidsminder.json",
        raw / "runor_api_2020.json",
        accessed_at="2026-09-07",
    )
    validate_foreign_keys(dataset)

    stones = {stone.stone_id: stone for stone in dataset.stones}
    assert set(stones) == {"DR42", "Q2", "DR7"}
    assert stones["DR42"].runor_id == "abc-111"
    assert "P1260/UUID" in stones["DR42"].record_note
    assert stones["DR7"].period == "middelalder"
    # Wikidata P3596 links DR 42 to locality 100; locality 400 is unrelated.
    assert [link.observation_id for link in dataset.identity_links] == ["fortidsminder:100"]
    assert [obs.source_record_id for obs in dataset.registered_observations] == ["100"]
    reviewed = {
        (item.stone_id, item.role)
        for item in dataset.locations
        if item.review_status is ReviewStatus.REVIEWED
    }
    assert ("DR42", LocationRole.ORIGINAL) in reviewed
    counts = dataset_counts(dataset)
    assert counts["stones"] == 3
    assert counts["identity_links"] == 1


def test_validate_foreign_keys_rejects_dangling_reference(raw):
    dataset = build_dataset(raw / "runestone_research.json", accessed_at="2026-09-07")
    dataset.locations[0].stone_id = "missing"
    with pytest.raises(ValueError, match="unknown stone_id"):
        validate_foreign_keys(dataset)


def test_writers_produce_csv_tables_and_map_layer(raw, tmp_path):
    dataset = build_dataset(
        raw / "runestone_research.json",
        raw / "fund_og_fortidsminder.json",
        raw / "runor_api_2020.json",
        accessed_at="2026-09-07",
    )
    out = tmp_path / "derived"
    write_dataset(dataset, out)
    assert {path.stem for path in out.glob("*.csv")} == set(TABLES)
    with (out / "stones.csv").open(encoding="utf-8") as handle:
        assert len(list(csv.DictReader(handle))) == 3

    geojson = tmp_path / "layer.geojson"
    count = write_location_geojson(dataset, geojson)
    features = json.loads(geojson.read_text(encoding="utf-8"))["features"]
    assert count == len(features) > 0
    assert {feature["properties"]["site_type"] for feature in features} == {"runesten"}
    # One feature per stone and role; registered locations stay off the map.
    keys = [
        (f["properties"]["source_id"], f["properties"]["extra"]["location_role"]) for f in features
    ]
    assert len(keys) == len(set(keys))
    assert "registered_location" not in {role for _, role in keys}


def test_build_runestones_uses_cached_raw_files(raw, tmp_path):
    report = build_runestones(raw, tmp_path / "processed", tmp_path / "derived")
    assert (tmp_path / "processed" / "runesten_lokationer.geojson").is_file()
    assert (tmp_path / "derived" / "stones.csv").is_file()
    assert report.counts["stones"] == 3
    assert "runestones:" in report.summary()


def test_runor_uuid():
    assert runor_uuid("https://runor.example/abc-111/") == "abc-111"
    assert runor_uuid("") == ""
