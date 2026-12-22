from pathlib import Path

import pytest

from oldtidskort import paths
from oldtidskort.paths import (
    ROOT_ENV_VAR,
    ProjectRootNotFoundError,
    find_project_root,
    project_paths,
)

REPO_ROOT = Path(__file__).resolve().parents[1]


def _write_pyproject(directory: Path, name: str) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "pyproject.toml").write_text(f'[project]\nname = "{name}"\n', encoding="utf-8")


def test_env_var_overrides_discovery(tmp_path, monkeypatch):
    monkeypatch.setenv(ROOT_ENV_VAR, str(tmp_path))
    assert find_project_root(REPO_ROOT) == tmp_path.resolve()
    resolved = project_paths()
    assert resolved.root == tmp_path.resolve()
    assert resolved.web_data_file == tmp_path.resolve() / "web/public/data/lokaliteter.json"


def test_discovers_root_by_walking_up(tmp_path, monkeypatch):
    monkeypatch.delenv(ROOT_ENV_VAR, raising=False)
    _write_pyproject(tmp_path / "project", "oldtidskort")
    nested = tmp_path / "project" / "web" / "src"
    nested.mkdir(parents=True)
    assert find_project_root(nested) == (tmp_path / "project").resolve()


def test_ignores_other_projects_on_the_way_up(tmp_path, monkeypatch):
    monkeypatch.delenv(ROOT_ENV_VAR, raising=False)
    _write_pyproject(tmp_path / "project", "oldtidskort")
    _write_pyproject(tmp_path / "project" / "vendor", "something-else")
    assert find_project_root(tmp_path / "project" / "vendor") == (tmp_path / "project").resolve()


def test_falls_back_to_source_checkout(tmp_path, monkeypatch):
    monkeypatch.delenv(ROOT_ENV_VAR, raising=False)
    assert find_project_root(tmp_path) == REPO_ROOT


def test_fails_clearly_outside_a_checkout(tmp_path, monkeypatch):
    # A non-editable install: the package lives in site-packages, not a checkout.
    monkeypatch.delenv(ROOT_ENV_VAR, raising=False)
    monkeypatch.setattr(paths, "_PACKAGE_ROOT", tmp_path / "lib" / "python3.13")
    with pytest.raises(ProjectRootNotFoundError, match=ROOT_ENV_VAR):
        find_project_root(tmp_path)


def test_uses_cwd_by_default(tmp_path, monkeypatch):
    monkeypatch.delenv(ROOT_ENV_VAR, raising=False)
    _write_pyproject(tmp_path, "oldtidskort")
    monkeypatch.chdir(tmp_path)
    assert find_project_root() == tmp_path.resolve()


@pytest.mark.parametrize(
    ("attribute", "relative"),
    [
        ("DATA_DIR", "data"),
        ("RAW_DIR", "data/raw"),
        ("INTERIM_DIR", "data/interim"),
        ("PROCESSED_DIR", "data/processed"),
        ("CURATED_DIR", "data/curated"),
        ("DERIVED_DIR", "data/derived"),
        ("RUNESTONES_DIR", "data/derived/runestones"),
        ("PLACENAME_SUFFIXES_DIR", "data/curated/placename_suffixes"),
        ("WEB_DIR", "web"),
        ("WEB_DATA_FILE", "web/public/data/lokaliteter.json"),
        ("SITE_DIST_DIR", "web/dist"),
    ],
)
def test_module_constants_hang_off_the_root(attribute, relative):
    assert getattr(paths, attribute) == paths.ROOT_DIR / relative


def test_curated_data_exists_in_this_checkout():
    resolved = project_paths(REPO_ROOT)
    assert (resolved.placename_suffixes_dir / "suffixes.csv").is_file()
    assert (resolved.runestones_dir / "stones.csv").is_file()
