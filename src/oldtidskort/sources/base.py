"""The `Source` protocol and the source registry."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Protocol, runtime_checkable

from ..core.models import Site


@runtime_checkable
class Source(Protocol):
    """Contract for a data source: fetch raw data and translate it to `Site`."""

    name: str
    license: str
    homepage: str

    def fetch(self, raw_dir: Path, refresh: bool = False) -> Path:
        """Download the raw data and return the path to the file (cache-friendly)."""
        ...

    def parse(self, raw_path: Path) -> Iterator[Site]:
        """Translate raw data into canonical `Site` objects."""
        ...


REGISTRY: dict[str, Source] = {}


def register(source: Source) -> Source:
    REGISTRY[source.name] = source
    return source
