"""Canonical data model. Every source is normalised to `Site`.

Enum *values* are Danish: they are part of the data contract with the web map.
"""

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field, HttpUrl


class Period(StrEnum):
    """Coarse period division used for filtering in the map."""

    STENALDER = "stenalder"
    BRONZEALDER = "bronzealder"
    JERNALDER = "jernalder"
    VIKINGETID = "vikingetid"
    MIDDELALDER = "middelalder"
    RENAESSANCE = "renaessance"
    UKENDT = "ukendt"


class SiteType(StrEnum):
    BYNAVN = "bynavn"
    GRAVHOEJ = "gravhoej"
    KIRKE = "kirke"
    RUNESTEN = "runesten"


class Site(BaseModel):
    """One historical point on the map."""

    id: str = Field(description="Stable id: '<source>:<source id>'")
    source: str
    source_id: str
    site_type: SiteType
    name: str | None = None
    description: str | None = None

    # Geometry in WGS84 (EPSG:4326); projection happens in core.geo.
    lon: float
    lat: float

    period: Period = Period.UKENDT
    period_raw: str | None = Field(default=None, description="The source's own period text")
    year_from: int | None = None
    year_to: int | None = None

    municipality: str | None = None
    parish: str | None = None
    url: HttpUrl | None = None
    license: str | None = None
    extra: dict[str, Any] = Field(default_factory=dict)
