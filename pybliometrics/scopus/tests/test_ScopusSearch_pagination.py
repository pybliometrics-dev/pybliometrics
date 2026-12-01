"""Offline tests for Scopus Search pagination."""

from configparser import ConfigParser
from types import SimpleNamespace

import pytest

from pybliometrics.scopus import ScopusSearch
from pybliometrics.superclasses import base, search


@pytest.mark.parametrize(
    "start, expected_offsets", [(0, [0, 2, 4]), (3, [3, 5]), ("3", [3, 5])]
)
def test_offset_pagination_stops_after_last_result(
        monkeypatch, tmp_path, start, expected_offsets):
    config = ConfigParser()
    config["Directories"] = {"ScopusSearch": str(tmp_path)}
    (tmp_path / "STANDARD").mkdir()
    monkeypatch.setattr(search, "get_config", lambda: config)

    entries = [{"eid": str(i)} for i in range(6)]
    offsets = []

    def get_content(url, api, params, **kwds):
        offset = int(params["start"])
        offsets.append(offset)
        assert offset < len(entries)
        response = {"search-results": {
            "opensearch:totalResults": str(len(entries)),
            "entry": entries[offset:offset + params["count"]],
        }}
        return SimpleNamespace(headers={}, json=lambda: response)

    monkeypatch.setattr(base, "get_content", get_content)
    result = ScopusSearch("TITLE(example)", subscriber=False, start=start, count=2)

    assert offsets == expected_offsets
    assert result.get_eids() == [entry["eid"] for entry in entries[int(start):]]
