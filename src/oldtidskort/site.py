"""Data for the static web map, and validation of a built site.

`build_site_data` turns the processed GeoJSON layers into the compact
`lokaliteter.json` (format ``oldtidskort-v2``) that the web map fetches from
``./data/lokaliteter.json``. Each feature becomes one array row::

    [lon, lat, id, site_type, name, description, period, period_raw, url,
     extra, municipality]

The row layout is a contract with the frontend; do not reorder it.

`validate_site` checks a built site directory (normally `web/dist`) before
deployment.
"""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

DATA_FORMAT = "oldtidskort-v2"
#: Path of the data file inside a built site; the web map fetches it from here.
SITE_DATA_PATH = Path("data") / "lokaliteter.json"
#: Site types the published map must contain at least one feature of.
REQUIRED_KINDS = ("gravhoej", "runesten", "bynavn", "kirke")
#: Minimum feature count per site type for a deployable site: about 80% of the
#: counts in December 2026 (96,791 / 308 / 8,644 / 3,017). The weekly deploy is
#: unattended, so a partial upstream answer must fail here instead of going
#: live. Raise these when the sources grow; lower them only on purpose.
MIN_COUNTS: dict[str, int] = {
    "gravhoej": 77_000,
    "runesten": 240,
    "bynavn": 6_900,
    "kirke": 2_400,
}
#: Map layer file in `data/processed/` -> the build command that produces it.
LAYERS: dict[str, str] = {
    "fund_og_fortidsminder.geojson": "fund_og_fortidsminder",
    "runesten_lokationer.geojson": "runestones",
    "bynavne_osm.geojson": "bynavne_osm",
    "kirker_osm.geojson": "kirker_osm",
}


class MissingInputError(FileNotFoundError):
    """Processed input layers are missing; the message names what to build."""


class SiteValidationError(ValueError):
    """A built site directory is incomplete or its data is invalid."""


def layer_paths(processed_dir: Path) -> tuple[Path, ...]:
    """The processed map layers, in the order they are written to the site data."""
    return tuple(processed_dir / name for name in LAYERS)


def compact_feature(feature: dict[str, Any]) -> list[Any]:
    """One GeoJSON feature as a compact `oldtidskort-v2` row."""
    props = feature["properties"]
    details = props.get("extra") or {}
    if isinstance(details, str):
        details = json.loads(details)
    return [
        *[round(value, 6) for value in feature["geometry"]["coordinates"][:2]],
        props["id"],
        props.get("site_type"),
        props.get("name"),
        details.get("anlaegsbetegnelse") or props.get("description"),
        props.get("period", "ukendt"),
        props.get("period_raw"),
        props.get("url"),
        details,
        props.get("municipality"),
    ]


def compact_payload(sources: tuple[Path, ...]) -> tuple[int, str]:
    """Serialise the given GeoJSON files as one compact payload. Returns (count, JSON)."""
    features: list[list[Any]] = []
    for source in sources:
        payload = json.loads(source.read_text(encoding="utf-8"))
        features.extend(compact_feature(feature) for feature in payload["features"])
    text = json.dumps(
        {"format": DATA_FORMAT, "features": features},
        ensure_ascii=False,
        separators=(",", ":"),
    )
    return len(features), text


def missing_inputs_message(missing: list[Path]) -> str:
    commands = sorted({f"oldtidskort build {LAYERS.get(path.name, 'all')}" for path in missing})
    names = ", ".join(str(path) for path in missing)
    return (
        f"Missing processed data: {names}. Run "
        + " and ".join(f"'uv run {command}'" for command in commands)
        + " (or 'uv run oldtidskort build all' / 'make data') first."
    )


def build_site_data(sources: tuple[Path, ...], target: Path) -> tuple[int, Path]:
    """Write the compact site data for `sources` to `target`. Returns (count, target)."""
    missing = [source for source in sources if not source.exists()]
    if missing:
        raise MissingInputError(missing_inputs_message(missing))
    count, text = compact_payload(sources)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    return count, target


@dataclass(frozen=True)
class SiteSummary:
    data_file: Path
    counts: Counter[str]
    size_bytes: int

    @property
    def total(self) -> int:
        return sum(self.counts.values())

    def summary(self) -> str:
        kinds = ", ".join(f"{kind}: {self.counts[kind]:,}" for kind in REQUIRED_KINDS)
        return f"{self.total:,} features ({kinds}); {self.size_bytes / 1_000_000:.1f} MB"


def validate_site(dist_dir: Path, min_counts: Mapping[str, int] | None = None) -> SiteSummary:
    """Check that `dist_dir` is a deployable site. Raises `SiteValidationError`.

    Every type in `REQUIRED_KINDS` needs at least one feature; with
    `min_counts` (normally `MIN_COUNTS`) each listed type needs at least that many.
    """
    index = dist_dir / "index.html"
    if not index.is_file():
        raise SiteValidationError(f"{index} is missing")
    # The build prerenders the app (web/vite.config.ts) so the page has content
    # without JavaScript; an index.html without the heading lost that step.
    if "<h1" not in index.read_text(encoding="utf-8"):
        raise SiteValidationError(f"{index} has no prerendered <h1> (page is empty without JS)")
    data_file = dist_dir / SITE_DATA_PATH
    if not data_file.is_file():
        raise SiteValidationError(f"{data_file} is missing (run 'oldtidskort site data' first)")
    try:
        payload = json.loads(data_file.read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise SiteValidationError(f"{data_file} is not valid JSON: {error}") from error
    if not isinstance(payload, dict) or payload.get("format") != DATA_FORMAT:
        raise SiteValidationError(f"Unexpected data format in {data_file} (want {DATA_FORMAT})")
    counts: Counter[str] = Counter(row[3] for row in payload.get("features", []))
    missing = [kind for kind in REQUIRED_KINDS if counts[kind] == 0]
    if missing:
        raise SiteValidationError(f"No features of type: {', '.join(missing)}")
    too_few = [
        f"{kind}: {counts[kind]:,} < {minimum:,}"
        for kind, minimum in (min_counts or {}).items()
        if counts[kind] < minimum
    ]
    if too_few:
        raise SiteValidationError(
            "Too few features (incomplete source data?): " + "; ".join(too_few)
        )
    return SiteSummary(data_file=data_file, counts=counts, size_bytes=data_file.stat().st_size)
