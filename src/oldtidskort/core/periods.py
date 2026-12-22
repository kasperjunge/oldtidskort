"""Mapping from the sources' free-text periods to our `Period`."""

from __future__ import annotations

from .models import Period

# The sources (especially Fund og Fortidsminder) use many variants; extend as
# needed. The keywords are Danish because the source texts are.
_KEYWORDS: list[tuple[str, Period]] = [
    ("vikingetid", Period.VIKINGETID),
    ("viking", Period.VIKINGETID),
    ("middelalder", Period.MIDDELALDER),
    ("renæssance", Period.RENAESSANCE),
    ("bronzealder", Period.BRONZEALDER),
    ("jernalder", Period.JERNALDER),
    ("stenalder", Period.STENALDER),
    ("neolit", Period.STENALDER),
    ("mesolit", Period.STENALDER),
]


def parse_period(raw: str | None) -> Period:
    if not raw:
        return Period.UKENDT
    text = raw.casefold()
    for keyword, period in _KEYWORDS:
        if keyword in text:
            return period
    return Period.UKENDT


# Rough year boundaries for the Danish periodisation (the Viking Age is taken as
# c. 750-1050, the Middle Ages run until the Reformation in 1536).
def period_for_year(year: int | None) -> Period:
    if year is None:
        return Period.UKENDT
    if year < -1700:
        return Period.STENALDER
    if year < -500:
        return Period.BRONZEALDER
    if year < 750:
        return Period.JERNALDER
    if year < 1050:
        return Period.VIKINGETID
    if year < 1536:
        return Period.MIDDELALDER
    return Period.RENAESSANCE
