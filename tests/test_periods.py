from oldtidskort.core.models import Period
from oldtidskort.core.periods import parse_period, period_for_year


def test_recognises_known_periods():
    assert parse_period("Yngre vikingetid") is Period.VIKINGETID
    assert parse_period("Middelalder, 1200-tallet") is Period.MIDDELALDER
    assert parse_period(None) is Period.UKENDT
    assert parse_period("noget helt andet") is Period.UKENDT


def test_period_for_year_boundaries():
    assert period_for_year(None) is Period.UKENDT
    assert period_for_year(965) is Period.VIKINGETID
    assert period_for_year(1050) is Period.MIDDELALDER
    assert period_for_year(1536) is Period.RENAESSANCE
