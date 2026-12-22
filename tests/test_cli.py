"""Smoke tests for the CLI. No network: only commands that work on local files."""

import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from oldtidskort import cli
from oldtidskort.cli import app
from oldtidskort.paths import ROOT_ENV_VAR
from oldtidskort.pipeline import BuildReport
from oldtidskort.site import LAYERS

runner = CliRunner()
KINDS = {
    "fund_og_fortidsminder.geojson": "gravhoej",
    "runesten_lokationer.geojson": "runesten",
    "bynavne_osm.geojson": "bynavn",
    "kirker_osm.geojson": "kirke",
}


@pytest.fixture
def project(tmp_path, monkeypatch) -> Path:
    """A throwaway project root with one processed feature per map layer."""
    monkeypatch.setenv(ROOT_ENV_VAR, str(tmp_path))
    processed = tmp_path / "data" / "processed"
    processed.mkdir(parents=True)
    for name in LAYERS:
        feature = {
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [10.0, 56.0]},
            "properties": {"id": f"{name}:1", "site_type": KINDS[name], "extra": None},
        }
        payload = {"type": "FeatureCollection", "features": [feature]}
        (processed / name).write_text(json.dumps(payload), encoding="utf-8")
    return tmp_path


def test_sources_lists_registry_and_runestones():
    result = runner.invoke(app, ["sources"])
    assert result.exit_code == 0, result.output
    for name in ("fund_og_fortidsminder", "bynavne_osm", "kirker_osm", "runesten", "runestones"):
        assert name in result.output


def test_build_rejects_unknown_target():
    result = runner.invoke(app, ["build", "nope"])
    assert result.exit_code != 0
    assert "unknown build target" in result.output


def test_build_map_builds_exactly_the_map_layers(project, monkeypatch):
    calls: list[tuple[str, bool]] = []

    def fake_build(name, raw_dir, out_dir, refresh=False):
        calls.append((name, refresh))
        return BuildReport(source=name)

    monkeypatch.setattr(cli, "build", fake_build)
    monkeypatch.setattr(
        cli, "_build_runestones", lambda refresh: calls.append(("runestones", refresh))
    )
    result = runner.invoke(app, ["build", "map", "--refresh"])
    assert result.exit_code == 0, result.output
    # Registry sources first: the runestone build reads their raw cache.
    assert calls == [
        ("fund_og_fortidsminder", True),
        ("bynavne_osm", True),
        ("kirker_osm", True),
        ("runestones", True),
    ]
    assert {name for name, _ in calls} == set(LAYERS.values())


def test_site_data_writes_default_web_data_file(project):
    result = runner.invoke(app, ["site", "data"])
    assert result.exit_code == 0, result.output
    target = project / "web" / "public" / "data" / "lokaliteter.json"
    payload = json.loads(target.read_text(encoding="utf-8"))
    assert payload["format"] == "oldtidskort-v2"
    assert sorted(row[3] for row in payload["features"]) == [
        "bynavn",
        "gravhoej",
        "kirke",
        "runesten",
    ]


def test_site_data_honours_out(project, tmp_path):
    out = tmp_path / "elsewhere" / "data.json"
    result = runner.invoke(app, ["site", "data", "--out", str(out)])
    assert result.exit_code == 0, result.output
    assert json.loads(out.read_text(encoding="utf-8"))["format"] == "oldtidskort-v2"


def test_site_data_explains_missing_inputs(project):
    (project / "data" / "processed" / "runesten_lokationer.geojson").unlink()
    result = runner.invoke(app, ["site", "data"])
    assert result.exit_code == 1
    assert "oldtidskort build runestones" in result.output


def test_site_validate_round_trip(project):
    dist = project / "web" / "dist"
    written = runner.invoke(app, ["site", "data", "--out", str(dist / "data" / "lokaliteter.json")])
    assert written.exit_code == 0, written.output
    (dist / "index.html").write_text("<!doctype html><h1>Oldtidskort</h1>", encoding="utf-8")

    result = runner.invoke(app, ["site", "validate", "--no-min-counts"])
    assert result.exit_code == 0, result.output
    assert "Validated: 4 features" in result.output

    strict = runner.invoke(app, ["site", "validate"])
    assert strict.exit_code == 1
    assert "Too few features" in strict.output


def test_site_validate_fails_on_incomplete_site(tmp_path):
    result = runner.invoke(app, ["site", "validate", str(tmp_path)])
    assert result.exit_code == 1
    assert "index.html" in result.output
