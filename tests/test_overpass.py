import json

import pytest

from oldtidskort.core.overpass import IncompleteOverpassResponse, check_payload


def _payload(**fields) -> bytes:
    return json.dumps({"elements": [{"type": "node", "id": 1}], **fields}).encode()


def test_accepts_a_complete_result():
    check_payload(_payload())
    check_payload(_payload(remark="runtime remark: nothing to report"))


@pytest.mark.parametrize(
    "content",
    [
        _payload(remark='runtime error: Query timed out in "query" at line 4 after 601 seconds.'),
        _payload(remark="runtime error: Query run out of memory using about 2048 MB of RAM."),
        b"<html>rate limited</html>",
        b'{"version": 0.6}',
    ],
)
def test_rejects_partial_or_malformed_results(content):
    with pytest.raises(IncompleteOverpassResponse):
        check_payload(content)
