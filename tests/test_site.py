import json
from pathlib import Path
from typing import Any

import pytest

from oldtidskort.site import (
    DATA_FORMAT,
    LAYERS,
    MissingInputError,
    SiteValidationError,
    build_site_data,
    compact_feature,
    layer_paths,
    validate_site,
)


def _feature(site_type: str, source_id: str, **props: Any) -> dict[str, Any]:
    return {
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [10.0, 56.0]},
        "properties": {
            "id": f"source:{source_id}",
            "site_type": site_type,
            "name": "Et sted",
            "period": "vikingetid",
            "period_raw": "970",
            "municipality": "Vejle",
            "url": "https://example.com",
            "extra": '{"katalognummer":"DR 1"}',
            **props,
        },
    }


def _collection(*features: dict[str, Any]) -> dict[str, Any]:
    return {"type": "FeatureCollection", "features": list(features)}


def _write(path: Path, payload: dict[str, Any]) -> Path:
    path.write_text(json.dumps(payload), encoding="utf-8")
    return path


def test_compact_feature_matches_the_v2_row_layout():
    """The row layout is a contract with the web map (identical to main)."""
    feature = {
        "type": "Feature",
        "geometry": {"type": "Point", "coordinates": [9.123456789, 55.987654321]},
        "properties": {
            "id": "fund_og_fortidsminder:23",
            "site_type": "gravhoej",
            "name": "Høj",
            "description": "Rundhøj",
            "period": "bronzealder",
            "period_raw": "Bronzealder",
            "municipality": "Vejle",
            "url": "https://example.test/23",
            "extra": '{"anlaegsbetegnelse":"Rundhøj","fredet":true}',
        },
    }
    assert compact_feature(feature) == [
        9.123457,
        55.987654,
        "fund_og_fortidsminder:23",
        "gravhoej",
        "Høj",
        "Rundhøj",
        "bronzealder",
        "Bronzealder",
        "https://example.test/23",
        {"anlaegsbetegnelse": "Rundhøj", "fredet": True},
        "Vejle",
    ]


def test_compact_feature_defaults():
    feature = {
        "geometry": {"type": "Point", "coordinates": [10, 56]},
        "properties": {"id": "x", "description": "beskrivelse", "extra": None},
    }
    assert compact_feature(feature) == [
        10,
        56,
        "x",
        None,
        None,
        "beskrivelse",
        "ukendt",
        None,
        None,
        {},
        None,
    ]


def test_compact_feature_accepts_dict_extra():
    """The runestone layer stores `extra` as an object rather than a JSON string."""
    row = compact_feature(_feature("runesten", "Q1", extra={"katalognummer": "DR 42"}))
    assert row[9] == {"katalognummer": "DR 42"}


def test_site_data_contains_all_four_layers(tmp_path):
    sources = tuple(
        _write(tmp_path / f"{kind}.geojson", _collection(_feature(kind, source_id)))
        for kind, source_id in (
            ("gravhoej", "1"),
            ("runesten", "Q1"),
            ("bynavn", "node/1"),
            ("kirke", "way/1"),
        )
    )
    count, target = build_site_data(sources, tmp_path / "out" / "lokaliteter.json")

    text = target.read_text(encoding="utf-8")
    payload = json.loads(text)
    assert count == 4
    assert payload["format"] == DATA_FORMAT == "oldtidskort-v2"
    assert [row[3] for row in payload["features"]] == ["gravhoej", "runesten", "bynavn", "kirke"]
    assert payload["features"][1][9]["katalognummer"] == "DR 1"
    # Compact serialisation, UTF-8 without escapes (same bytes as before).
    assert text == json.dumps(payload, ensure_ascii=False, separators=(",", ":"))


def test_site_data_names_the_missing_build(tmp_path):
    sources = layer_paths(tmp_path)
    with pytest.raises(MissingInputError) as error:
        build_site_data(sources, tmp_path / "lokaliteter.json")
    message = str(error.value)
    for command in set(LAYERS.values()):
        assert f"oldtidskort build {command}" in message
    assert not (tmp_path / "lokaliteter.json").exists()


def test_layer_order_is_unchanged(tmp_path):
    assert [path.name for path in layer_paths(tmp_path)] == [
        "fund_og_fortidsminder.geojson",
        "runesten_lokationer.geojson",
        "bynavne_osm.geojson",
        "kirker_osm.geojson",
    ]


def _site(tmp_path: Path, kinds: tuple[str, ...], *, fmt: str = DATA_FORMAT) -> Path:
    dist = tmp_path / "dist"
    (dist / "data").mkdir(parents=True)
    (dist / "index.html").write_text("<!doctype html><h1>Oldtidskort</h1>", encoding="utf-8")
    rows = [[10, 56, f"id{i}", kind] for i, kind in enumerate(kinds)]
    payload = {"format": fmt, "features": rows}
    (dist / "data" / "lokaliteter.json").write_text(json.dumps(payload), encoding="utf-8")
    return dist


def test_validate_site_passes_with_every_kind(tmp_path):
    dist = _site(tmp_path, ("gravhoej", "gravhoej", "runesten", "bynavn", "kirke"))
    summary = validate_site(dist)
    assert summary.total == 5
    assert summary.counts["gravhoej"] == 2
    assert "5 features" in summary.summary()
    assert "MB" in summary.summary()


def test_validate_site_fails_on_missing_kind(tmp_path):
    dist = _site(tmp_path, ("gravhoej", "runesten", "bynavn"))
    with pytest.raises(SiteValidationError, match="kirke"):
        validate_site(dist)


def test_validate_site_fails_on_wrong_format(tmp_path):
    dist = _site(tmp_path, ("gravhoej", "runesten", "bynavn", "kirke"), fmt="v1")
    with pytest.raises(SiteValidationError, match="format"):
        validate_site(dist)


def test_validate_site_fails_without_index(tmp_path):
    dist = _site(tmp_path, ("gravhoej", "runesten", "bynavn", "kirke"))
    (dist / "index.html").unlink()
    with pytest.raises(SiteValidationError, match=r"index\.html"):
        validate_site(dist)


def test_validate_site_fails_without_data(tmp_path):
    dist = _site(tmp_path, ("gravhoej",))
    (dist / "data" / "lokaliteter.json").unlink()
    with pytest.raises(SiteValidationError, match=r"lokaliteter\.json"):
        validate_site(dist)


def test_validate_site_enforces_minimum_counts(tmp_path):
    dist = _site(tmp_path, ("gravhoej", "gravhoej", "runesten", "bynavn", "kirke"))
    assert validate_site(dist, {"gravhoej": 2}).total == 5
    with pytest.raises(SiteValidationError, match=r"gravhoej: 2 < 3"):
        validate_site(dist, {"gravhoej": 3, "kirke": 1})


def test_validate_site_fails_without_prerendered_content(tmp_path):
    dist = _site(tmp_path, ("gravhoej", "runesten", "bynavn", "kirke"))
    (dist / "index.html").write_text("<!doctype html><body></body>", encoding="utf-8")
    with pytest.raises(SiteValidationError, match="prerendered"):
        validate_site(dist)
