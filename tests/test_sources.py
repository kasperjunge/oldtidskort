"""Parser tests against saved responses from the real sources (see tests/fixtures/)."""

import json

from oldtidskort.core.models import Period, SiteType
from oldtidskort.core.wikidata import binding_value, catalog_key, entity_id, parse_point
from oldtidskort.sources import REGISTRY
from oldtidskort.sources.kirker import parse_osm_year


def test_fund_og_fortidsminder_filters_and_reprojects(fixture_path):
    sites = list(
        REGISTRY["fund_og_fortidsminder"].parse(fixture_path("fund_og_fortidsminder.json"))
    )
    # The road stone is not a burial mound and must be dropped.
    assert [s.source_id for s in sites] == ["170403-12", "020101-5"]
    assert sites[0].period is Period.BRONZEALDER
    assert sites[0].site_type is SiteType.GRAVHOEJ
    # The second feature came in UTM32N and must be reprojected to Denmark in WGS84.
    assert 8 < sites[1].lon < 13
    assert 55 < sites[1].lat < 57


def test_fund_og_fortidsminder_uses_unique_production_id(tmp_path):
    """Several monuments may share a site number without becoming duplicates."""
    payload = {
        "features": [
            {
                "id": f"fundogfortidsminder_punkt_fredet.{point_id}",
                "geometry": {"type": "Point", "coordinates": [10.0 + point_id / 1000, 56.0]},
                "properties": {
                    "lokalitet_punkt_lbnr": point_id,
                    "systemnr": systemnr,
                    "stednr": "060303",
                    "anlaegstype": "Rundhøj",
                    "datering": "Oldtid",
                    "url": f"https://example.test/Lokalitet/{systemnr}",
                },
            }
            for point_id, systemnr in ((101, 23), (102, 24))
        ]
    }
    path = tmp_path / "production.json"
    path.write_text(json.dumps(payload), encoding="utf-8")

    sites = list(REGISTRY["fund_og_fortidsminder"].parse(path))

    assert [site.source_id for site in sites] == ["23", "24"]
    assert len({site.id for site in sites}) == 2
    assert sites[0].extra == {
        "anlaegsbetegnelse": "Rundhøj",
        "fredet": True,
        "stednr": "060303",
    }
    assert str(sites[0].url) == "https://example.test/Lokalitet/23"


def test_kirker_parses_center_and_dating(fixture_path):
    sites = list(REGISTRY["kirker_osm"].parse(fixture_path("kirker_osm.json")))
    # The relation without geometry must be skipped.
    assert [s.name for s in sites] == ["Jelling Kirke", "Ny Kirke"]
    assert sites[0].year_from == 1001
    assert sites[0].period is Period.MIDDELALDER
    assert sites[1].period is Period.RENAESSANCE
    assert sites[0].url is not None


def test_kirker_year_variants():
    assert parse_osm_year("C12") == 1101
    assert parse_osm_year("~1150") == 1150
    assert parse_osm_year("1180-01-01") == 1180
    assert parse_osm_year("ukendt") is None
    assert parse_osm_year(None) is None


def test_runesten_from_wikidata(fixture_path):
    source = REGISTRY["runesten"]
    sites = list(source.parse_wikidata(fixture_path("runesten.json")))
    # The non-point geometry must be skipped.
    assert [s.source_id for s in sites] == ["Q207404", "Q123456"]
    assert sites[0].year_from == 965
    assert sites[0].extra["katalognummer"] == "DR 42"
    # Without a dating we assume the Viking Age.
    assert sites[1].period is Period.VIKINGETID


def test_curated_runestone_overrides_wikidata_without_duplicate(tmp_path, fixture_path):
    raw_path = tmp_path / "runesten.json"
    raw_path.write_text(fixture_path("runesten.json").read_text(encoding="utf-8"), encoding="utf-8")
    (tmp_path / "runesten.csv").write_text(
        "dr_nummer,navn,lon,lat,datering,kommune,kilde_url\n"
        "DR42,Den opdaterede Jellingsten,9.419,55.756,970,Vejle,https://example.com/dr42\n",
        encoding="utf-8",
    )

    sites = list(REGISTRY["runesten"].parse(raw_path))

    matches = [site for site in sites if site.extra.get("katalognummer") == "DR42"]
    assert len(matches) == 1
    assert matches[0].id == "runesten:Q207404"
    assert matches[0].name == "Den opdaterede Jellingsten"
    assert str(matches[0].url) == "https://example.com/dr42"


def test_bynavne_dated_by_suffix(fixture_path):
    sites = list(REGISTRY["bynavne_osm"].parse(fixture_path("bynavne_osm.json")))
    by_name = {site.name: site for site in sites}

    # The node without a coordinate and the single farm (outside PLACE_RANKS) are dropped.
    assert "Uden koordinat" not in by_name
    assert "Enkeltgården" not in by_name

    herlev = by_name["Herlev"]
    assert herlev.site_type is SiteType.BYNAVN
    assert herlev.period is Period.JERNALDER
    assert herlev.period_raw == "-lev"
    assert herlev.extra["suffix_family"] == "lev"
    assert herlev.extra["confidence"] == "high"
    assert herlev.year_from == 200

    assert by_name["Ballerup"].period is Period.VIKINGETID
    assert by_name["Hillerød"].period is Period.MIDDELALDER

    # Without a dated suffix we must not guess a period.
    gladsaxe = by_name["Gladsaxe"]
    assert gladsaxe.period is Period.UKENDT
    assert gladsaxe.extra["suffix_family"] is None


def test_wikidata_helpers():
    assert parse_point("Point(9.419 55.756)") == (9.419, 55.756)
    assert parse_point("Polygon((1 2))") is None
    assert parse_point("Point(a b)") is None
    assert catalog_key("DR 42") == catalog_key("dr42") == "DR42"
    assert catalog_key(None) == ""
    assert binding_value({"x": {"value": "y"}}, "x") == "y"
    assert binding_value({}, "x") == ""
    assert entity_id("http://www.wikidata.org/entity/Q42") == "Q42"
