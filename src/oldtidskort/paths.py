"""Single source of truth for every path in the repository.

The project root is resolved in this order:

1. The ``OLDTIDSKORT_ROOT`` environment variable, if set.
2. Walking up from the current working directory to the first directory with a
   ``pyproject.toml`` whose ``[project].name`` is ``"oldtidskort"``.
3. The source checkout this module lives in (``src/oldtidskort/paths.py``).
   This only works for an editable install (``uv sync``); a regular install
   lives in ``site-packages``, so outside a checkout the lookup fails with
   :class:`ProjectRootNotFoundError` instead of guessing a wrong root.

The module-level constants are resolved once at import time. Code that must
honour a root changed at runtime (for example the CLI under test) should call
:func:`project_paths` instead.

No other module may compute repository paths from ``__file__``.
"""

from __future__ import annotations

import os
import tomllib
from dataclasses import dataclass
from pathlib import Path

ROOT_ENV_VAR = "OLDTIDSKORT_ROOT"
PROJECT_NAME = "oldtidskort"
_PACKAGE_ROOT = Path(__file__).resolve().parents[2]


class ProjectRootNotFoundError(RuntimeError):
    """Raised when no oldtidskort checkout can be found."""


def _is_project_root(directory: Path) -> bool:
    pyproject = directory / "pyproject.toml"
    if not pyproject.is_file():
        return False
    try:
        data = tomllib.loads(pyproject.read_text(encoding="utf-8"))
    except (OSError, tomllib.TOMLDecodeError):
        return False
    project = data.get("project")
    return isinstance(project, dict) and project.get("name") == PROJECT_NAME


def find_project_root(start: Path | None = None) -> Path:
    """Return the project root (see the module docstring for the lookup order)."""
    override = os.environ.get(ROOT_ENV_VAR)
    if override:
        return Path(override).expanduser().resolve()
    current = (start or Path.cwd()).resolve()
    for directory in (current, *current.parents):
        if _is_project_root(directory):
            return directory
    if _is_project_root(_PACKAGE_ROOT):
        return _PACKAGE_ROOT
    raise ProjectRootNotFoundError(
        f"Could not find the {PROJECT_NAME} project root from {current}. "
        f"Run inside the repository checkout or set {ROOT_ENV_VAR}."
    )


@dataclass(frozen=True)
class ProjectPaths:
    """All well-known paths, derived from one project root."""

    root: Path

    @property
    def data_dir(self) -> Path:
        return self.root / "data"

    @property
    def raw_dir(self) -> Path:
        return self.data_dir / "raw"

    @property
    def interim_dir(self) -> Path:
        return self.data_dir / "interim"

    @property
    def processed_dir(self) -> Path:
        return self.data_dir / "processed"

    @property
    def curated_dir(self) -> Path:
        """Hand-curated data. Edited by people, reviewed in pull requests."""
        return self.data_dir / "curated"

    @property
    def derived_dir(self) -> Path:
        """Committed, generated snapshots. Never edited by hand."""
        return self.data_dir / "derived"

    @property
    def runestones_dir(self) -> Path:
        return self.derived_dir / "runestones"

    @property
    def placename_suffixes_dir(self) -> Path:
        return self.curated_dir / "placename_suffixes"

    @property
    def web_dir(self) -> Path:
        return self.root / "web"

    @property
    def web_data_file(self) -> Path:
        return self.web_dir / "public" / "data" / "lokaliteter.json"

    @property
    def site_dist_dir(self) -> Path:
        return self.web_dir / "dist"


def project_paths(start: Path | None = None) -> ProjectPaths:
    """Resolve the project paths now, honouring the current environment."""
    return ProjectPaths(find_project_root(start))


_DEFAULT = project_paths()

ROOT_DIR = _DEFAULT.root
DATA_DIR = _DEFAULT.data_dir
RAW_DIR = _DEFAULT.raw_dir
INTERIM_DIR = _DEFAULT.interim_dir
PROCESSED_DIR = _DEFAULT.processed_dir
CURATED_DIR = _DEFAULT.curated_dir
DERIVED_DIR = _DEFAULT.derived_dir
RUNESTONES_DIR = _DEFAULT.runestones_dir
PLACENAME_SUFFIXES_DIR = _DEFAULT.placename_suffixes_dir
WEB_DIR = _DEFAULT.web_dir
WEB_DATA_FILE = _DEFAULT.web_data_file
SITE_DIST_DIR = _DEFAULT.site_dist_dir
