import json
import shutil

import pytest

from oldtidskort.core.models import Site, SiteType
from oldtidskort.pipeline import RUNESTONES, build, build_all, build_targets, validate
from oldtidskort.sources import REGISTRY


def _site(site_id: str, lon: float, lat: float) -> Site:
    return Site(
        id=site_id,
        source="test",
        source_id=site_id,
        site_type=SiteType.GRAVHOEJ,
        lon=lon,
        lat=lat,
    )


def test_validate_drops_duplicates_and_foreign_points():
    sites = [_site("a", 10.0, 56.0), _site("a", 10.0, 56.0), _site("b", 2.35, 48.85)]
    assert [s.id for s in validate(sites)] == ["a"]


def test_build_rejects_empty_source_without_writing_output(tmp_path):
    raw = tmp_path / "raw"
    raw.mkdir()
    (raw / "runesten.json").write_text('{"results":{"bindings":[]}}', encoding="utf-8")

    with pytest.raises(ValueError, match="no valid points"):
        build("runesten", raw, tmp_path / "out")

    assert not (tmp_path / "out" / "runesten.geojson").exists()


def test_build_all_writes_combined_dataset(tmp_path, fixture_path):
    """End-to-end against fixtures: fetch() reuses the cached raw file in raw_dir."""
    raw = tmp_path / "raw"
    raw.mkdir()
    for name in ("bynavne_osm", "fund_og_fortidsminder", "kirker_osm", "runesten"):
        shutil.copy(fixture_path(f"{name}.json"), raw / f"{name}.json")

    reports, paths = build_all(raw, tmp_path / "out")

    assert {r.source: r.kept for r in reports} == {
        "bynavne_osm": 6,
        "fund_og_fortidsminder": 2,
        "kirker_osm": 2,
        "runesten": 2,
    }
    combined = json.loads(paths[0].read_text(encoding="utf-8"))
    assert len(combined["features"]) == 12
    assert combined["features"][0]["geometry"]["type"] == "Point"
    assert {p.suffix for p in paths} == {".geojson", ".parquet"}
    # Output file names are part of the contract with `oldtidskort site data`.
    out_names = {path.name for path in (tmp_path / "out").iterdir()}
    for name in [*REGISTRY, "alle_lokaliteter"]:
        assert {f"{name}.geojson", f"{name}.parquet"} <= out_names


def test_build_targets_include_runestones():
    assert RUNESTONES in build_targets()
    assert set(REGISTRY) <= set(build_targets())
