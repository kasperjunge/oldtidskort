"""Geometry helpers: projection and simple sanity checks."""

from __future__ import annotations

from pyproj import Transformer

# Sources usually deliver UTM32N / ETRS89 (EPSG:25832); the map wants WGS84.
_UTM32_TO_WGS84 = Transformer.from_crs("EPSG:25832", "EPSG:4326", always_xy=True)

# Rough bounding box for Denmark incl. Bornholm, used to catch bad projections.
DK_BBOX = (7.5, 54.4, 15.5, 57.9)


def utm32_to_wgs84(easting: float, northing: float) -> tuple[float, float]:
    """Return ``(lon, lat)``."""
    lon, lat = _UTM32_TO_WGS84.transform(easting, northing)
    return lon, lat


def in_denmark(lon: float, lat: float) -> bool:
    min_lon, min_lat, max_lon, max_lat = DK_BBOX
    return min_lon <= lon <= max_lon and min_lat <= lat <= max_lat
