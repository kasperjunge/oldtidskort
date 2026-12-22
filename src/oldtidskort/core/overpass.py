"""Fetching OpenStreetMap data from the Overpass API.

Overpass can answer HTTP 200 with only part of the result when a query times
out or runs out of memory; it then adds a ``remark`` such as "runtime error:
Query timed out". Such a payload must never replace a complete cached one, so
it is rejected like a failed request.
"""

from __future__ import annotations

import json
from pathlib import Path

import httpx

from .http import client, request

# Overpass has several mirrors; we try them in order when one is busy.
OVERPASS_URLS = (
    "https://overpass-api.de/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
)


class IncompleteOverpassResponse(RuntimeError):
    """Overpass answered, but the payload is not a complete result."""


def check_payload(content: bytes) -> None:
    """Raise `IncompleteOverpassResponse` unless `content` is a complete result."""
    try:
        payload = json.loads(content)
    except json.JSONDecodeError as error:
        raise IncompleteOverpassResponse(f"response is not JSON: {error}") from error
    if not isinstance(payload, dict) or not isinstance(payload.get("elements"), list):
        raise IncompleteOverpassResponse("response has no 'elements' list")
    remark = str(payload.get("remark") or "")
    if "error" in remark.lower():
        raise IncompleteOverpassResponse(f"partial result: {remark}")


def fetch_overpass(query: str, target: Path) -> Path:
    """Run `query` against the first mirror that returns a complete result; write it to `target`."""
    errors: list[str] = []
    with client() as http:
        for url in OVERPASS_URLS:
            try:
                response = request(http, "POST", url, data={"data": query})
                check_payload(response.content)
            except (RuntimeError, httpx.HTTPError) as error:
                errors.append(f"{url}: {error}")
                continue
            target.write_bytes(response.content)
            return target
    raise RuntimeError("Overpass gave no complete result:\n  " + "\n  ".join(errors))
