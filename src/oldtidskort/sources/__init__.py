"""One module per data source. All implement the `Source` protocol in `base.py`."""

# Imported for their side effect: each module registers its source in REGISTRY.
from . import bynavne, fund_og_fortidsminder, kirker, runesten  # noqa: F401
from .base import REGISTRY, Source, register

__all__ = ["REGISTRY", "Source", "register"]
