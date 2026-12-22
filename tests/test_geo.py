from oldtidskort.core.geo import in_denmark, utm32_to_wgs84


def test_utm32_conversion_lands_in_denmark():
    lon, lat = utm32_to_wgs84(575000, 6225000)  # roughly Copenhagen
    assert in_denmark(lon, lat)
    assert round(lat) == 56


def test_point_outside_denmark_is_rejected():
    assert not in_denmark(2.35, 48.85)  # Paris
