"""Offline tests for Scopus Search pagination."""

from configparser import ConfigParser
from types import SimpleNamespace

import pytest

from pybliometrics.scopus import ScopusSearch
from pybliometrics.superclasses import base, search


@pytest.mark.parametrize(
    "start, count, expected_offsets",
    [(0, 2, [0, 2, 4]), (3, 2, [3, 5]), ("3", 2, [3, 5]), (3, "2", [3, 5])]
)
def test_offset_pagination_stops_after_last_result(
        monkeypatch, tmp_path, start, count, expected_offsets):
    config = ConfigParser()
    config["Directories"] = {"ScopusSearch": str(tmp_path)}
    (tmp_path / "STANDARD").mkdir()
    monkeypatch.setattr(search, "get_config", lambda: config)

    entries = [{"eid": str(i)} for i in range(6)]
    offsets = []

    def get_content(url, api, params, **kwds):
        offset = params["start"]
        offsets.append(offset)
        assert offset < len(entries)
        response = {"search-results": {
            "opensearch:totalResults": str(len(entries)),
            "entry": entries[offset:offset + params["count"]],
        }}
        return SimpleNamespace(headers={}, json=lambda: response)

    monkeypatch.setattr(base, "get_content", get_content)
    result = ScopusSearch("TITLE(example)", subscriber=False, start=start, count=count)

    assert offsets == expected_offsets
    expected_eids = [entry["eid"] for entry in entries[int(start):]]
    assert result.get_eids() == expected_eids
    assert result.get_results_size() == len(expected_eids)

    # Cached results yield the same size, without a request
    cached = ScopusSearch("TITLE(example)", subscriber=False, start=start, count=count)
    assert offsets == expected_offsets
    assert cached.get_results_size() == result.get_results_size()


@pytest.mark.parametrize("kwds", [
    {"start": -1}, {"start": "abc"}, {"start": "3.5"}, {"start": 3.5},
    {"start": None}, {"count": 0}, {"count": "0"}, {"count": "x"},
])
def test_invalid_pagination_parameters(monkeypatch, kwds):
    def fail(*args, **kwargs):
        raise AssertionError("No request expected")

    monkeypatch.setattr(search, "get_config", fail)
    monkeypatch.setattr(base, "get_content", fail)
    with pytest.raises(ValueError):
        ScopusSearch("TITLE(example)", subscriber=False, **kwds)
