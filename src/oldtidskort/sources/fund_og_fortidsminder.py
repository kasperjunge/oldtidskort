"""Burial mounds and other monuments from Fund og Fortidsminder (Slots- og Kulturstyrelsen).

Data is fetched from the agency's public WFS. Layer names are not hard-coded:
we read GetCapabilities and pick the point layers, so a rename at the provider
gives an understandable error instead of an empty dataset. Run
`oldtidskort inspect fund_og_fortidsminder` to see what the server offers.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any, ClassVar
from xml.etree.ElementTree import ParseError

import httpx

from ..core.geo import in_denmark, utm32_to_wgs84
from ..core.http import client
from ..core.models import Site, SiteType
from ..core.periods import parse_period
from ..core.wfs import capabilities, get_features, output_formats, pick_output_format
from .base import register

# The agency has moved the service between hosts; we try the known ones in order.
WFS_ENDPOINTS = (
    "https://www.kulturarv.dk/ffgeoserver/public/wfs",
    "https://www.kulturarv.dk/ffpublic/wfs",
    "https://www.kulturarv.dk/geoserver/wfs",
)

#: Point layers with monuments. Both protected and unprotected ones are needed:
#: far from all registered burial mounds are protected.
LAYER_HINTS = ("fundogfortidsminder", "fortidsminder")
POINT_HINTS = ("punkt", "point")

#: Field names vary between layers; we try the candidates in order.
FIELD_ALIASES: dict[str, tuple[str, ...]] = {
    # `stednr` identifies an archaeological area and is shared by many monuments.
    # Production's `systemnr` is the stable locality id; the point serial is the
    # best fallback when a locality id is missing.
    "id": (
        "systemnr",
        "lokalitet_punkt_lbnr",
        "stedid",
        "id",
        "objectid",
        "fid",
        "anlaegid",
        "stednr",
    ),
    "name": ("stednavn", "navn", "lokalitet", "anlaegsnavn"),
    "type": ("anlaegsbetegnelse", "anlaegstype", "anlaeg", "type", "betegnelse"),
    "period": ("datering", "periode", "dateringtekst"),
    "municipality": ("kommune", "kommunenavn"),
    "parish": ("sogn", "sognenavn"),
    "url": ("url",),
}


def _first(props: dict[str, Any], keys: tuple[str, ...]) -> str | None:
    """Look up case-insensitively: GeoServer layers mix upper and lower case."""
    lowered = {str(k).casefold(): v for k, v in props.items()}
    for key in keys:
        value = lowered.get(key)
        if value not in (None, ""):
            return str(value)
    return None


class FundOgFortidsminder:
    name = "fund_og_fortidsminder"
    license = "Offentlige data fra Slots- og Kulturstyrelsen — kreditér kilden"
    homepage = "https://www.kulturarv.dk/fundogfortidsminder/"

    #: Monument designations counted as burial mounds (Danish source vocabulary).
    #: The vocabulary is large; matching is substring-based and case-insensitive.
    barrow_terms: ClassVar[tuple[str, ...]] = (
        "rundhøj",
        "langhøj",
        "gravhøj",
        "højgruppe",
        "dysse",
        "jættestue",
        "stenkiste",
        "skibssætning",
        "gravplads",
        "gravhøje",
    )

    def endpoints(self) -> tuple[str, ...]:
        return WFS_ENDPOINTS

    def discover_layers(self, http: httpx.Client, endpoint: str) -> list[str]:
        """Point layers at the provider that look like they contain monuments."""
        names = []
        for feature_type in capabilities(http, endpoint):
            haystack = f"{feature_type.name} {feature_type.title}".casefold()
            if any(hint in haystack for hint in LAYER_HINTS) and any(
                hint in haystack for hint in POINT_HINTS
            ):
                names.append(feature_type.name)
        return names

    def fetch(self, raw_dir: Path, refresh: bool = False) -> Path:
        raw_dir.mkdir(parents=True, exist_ok=True)
        target = raw_dir / f"{self.name}.json"
        if target.exists() and not refresh:
            return target

        errors: list[str] = []
        with client() as http:
            for endpoint in self.endpoints():
                try:
                    layers = self.discover_layers(http, endpoint)
                    if not layers:
                        errors.append(f"{endpoint}: no point layers with monuments")
                        continue
                    output_format = pick_output_format(output_formats(http, endpoint))
                    features: list[dict[str, Any]] = []
                    for layer in layers:
                        features.extend(
                            get_features(http, endpoint, layer, output_format=output_format)
                        )
                    target.write_text(
                        json.dumps(
                            {"endpoint": endpoint, "layers": layers, "features": features},
                            ensure_ascii=False,
                        ),
                        encoding="utf-8",
                    )
                    return target
                except (RuntimeError, httpx.HTTPError, ParseError, ValueError) as error:
                    # An endpoint may have moved or be down; the next one may well work.
                    errors.append(f"{endpoint}: {error}")
        raise RuntimeError(
            "Could not fetch Fund og Fortidsminder from any known WFS:\n  " + "\n  ".join(errors)
        )

    def is_barrow(self, type_text: str | None) -> bool:
        if not type_text:
            return False
        lowered = type_text.casefold()
        return any(term in lowered for term in self.barrow_terms)

    def parse(self, raw_path: Path) -> Iterator[Site]:
        payload = json.loads(raw_path.read_text(encoding="utf-8"))
        for feature in payload.get("features", []):
            props = feature.get("properties") or {}
            type_text = _first(props, FIELD_ALIASES["type"])
            if not self.is_barrow(type_text):
                continue
            coords = _coordinates(feature)
            if coords is None:
                continue
            lon, lat = coords
            source_id = _first(props, FIELD_ALIASES["id"]) or str(feature.get("id", ""))
            if not source_id:
                continue
            period_raw = _first(props, FIELD_ALIASES["period"])
            yield Site(
                id=f"{self.name}:{source_id}",
                source=self.name,
                source_id=source_id,
                site_type=SiteType.GRAVHOEJ,
                name=_first(props, FIELD_ALIASES["name"]),
                description=type_text,
                lon=lon,
                lat=lat,
                period_raw=period_raw,
                period=parse_period(period_raw or type_text),
                municipality=_first(props, FIELD_ALIASES["municipality"]),
                parish=_first(props, FIELD_ALIASES["parish"]),
                url=_first(props, FIELD_ALIASES["url"]),
                license=self.license,
                extra={
                    "anlaegsbetegnelse": type_text,
                    "fredet": "punkt_fredet" in str(feature.get("id", "")),
                    "stednr": _first(props, ("stednr",)),
                },
            )


def _coordinates(feature: dict[str, Any]) -> tuple[float, float] | None:
    """Point coordinate in WGS84.

    We ask for EPSG:4326, but some layers ignore `srsName` and answer in UTM32N.
    Large values give that away, and then we reproject ourselves.
    """
    geometry = feature.get("geometry") or {}
    if geometry.get("type") != "Point":
        return None
    x, y = geometry["coordinates"][:2]
    if abs(x) > 180 or abs(y) > 90:
        x, y = utm32_to_wgs84(x, y)
    # Some servers answer lat/lon instead of lon/lat on WFS 1.1.0.
    if not in_denmark(x, y) and in_denmark(y, x):
        x, y = y, x
    return x, y


register(FundOgFortidsminder())
