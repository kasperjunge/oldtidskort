"""The suffix classification against the curated dataset."""

import pytest

from oldtidskort.core.models import Period
from oldtidskort.core.placenames import classify, load_suffixes


@pytest.mark.parametrize(
    ("name", "family", "period"),
    [
        ("Herlev", "lev", Period.JERNALDER),
        ("Store Heddinge", "inge", Period.JERNALDER),
        ("Farum", "um", Period.JERNALDER),
        ("Sæby", "by", Period.VIKINGETID),
        ("Vinderup", "torp", Period.VIKINGETID),
        ("Gentofte", "toft", Period.VIKINGETID),
        ("Birkerød", "roed", Period.MIDDELALDER),
    ],
)
def test_suffixes_are_dated(name, family, period):
    result = classify(name)
    assert result is not None
    assert result.family == family
    assert result.period is period


def test_longest_suffix_wins():
    """'-strup' is a torp form and must not match as '-rup' or '-up'."""
    result = classify("Vindstrup")
    assert result is not None
    assert result.suffix == "strup"


def test_compound_name_is_judged_on_last_word():
    result = classify("Kirke Hyllinge")
    assert result is not None
    assert result.family == "inge"


def test_unknown_suffix_gives_no_dating():
    assert classify("Randers") is None
    assert classify(None) is None
    assert classify("") is None


def test_too_short_stem_does_not_match():
    """'Tofte' is too short for the suffix to be separated with confidence."""
    assert classify("Tofte") is None


def test_exception_list_overrides_the_automatic_rules():
    # Rødovre sounds like the -rød pattern but is not a clearing name.
    assert classify("Rødovre") is None
    # Rødby has rød- as its first element; the suffix is -by.
    result = classify("Rødby")
    assert result is not None
    assert result.family == "by"


def test_all_suffixes_have_valid_period_and_confidence():
    for entry in load_suffixes():
        assert entry.confidence in {"high", "medium", "low"}
        assert isinstance(entry.period, Period)
        if entry.year_from is not None and entry.year_to is not None:
            assert entry.year_from < entry.year_to
