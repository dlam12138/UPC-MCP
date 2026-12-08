"""Closed-source fail-closed checks for timetable browser/CDP adoption."""

import asyncio

import pytest

from upc_mcp.errors import CLOSED_SOURCE_CODE
from upc_mcp.timetable_auth import (
    adopt_from_cdp,
    browser_login,
    find_edge,
    local_endpoint,
    write_candidate,
)
from upc_mcp.timetable_protocol import TimetableError


def test_timetable_auth_fails_closed(tmp_path):
    for call in (
        lambda: local_endpoint("http://127.0.0.1:9222"),
        lambda: find_edge(),
        lambda: write_candidate(tmp_path / "cand.dpapi", []),
    ):
        with pytest.raises(TimetableError) as err:
            call()
        assert err.value.code == CLOSED_SOURCE_CODE

    for coro in (
        adopt_from_cdp("ws://127.0.0.1:9222/devtools/page/1"),
        browser_login(),
    ):
        with pytest.raises(TimetableError) as err:
            asyncio.run(coro)
        assert err.value.code == CLOSED_SOURCE_CODE
