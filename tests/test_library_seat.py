"""Closed-source fail-closed checks and pure local helpers for library seat."""

import asyncio

import pytest

from upc_mcp.errors import CLOSED_SOURCE_CODE
from upc_mcp.library_auth import (
    adopt_from_cdp,
    browser_login,
    find_edge,
    local_endpoint,
    write_candidate,
)
from upc_mcp.library_seat import (
    LibraryError,
    LibrarySeatClient,
    LibraryUser,
    Reservation,
    identity_hash,
    minutes,
    overlaps,
    parse_filters,
    parse_layout,
    parse_reservations,
    parse_rooms,
    parse_user,
    reservation_active,
    reservation_matches,
    safe_date,
    safe_id,
    sign,
    signed_headers,
    signing_key,
)


def test_library_local_validators_and_pure_helpers():
    assert safe_id("room-1", "room_id") == "room-1"
    assert safe_date("2026-11-02") == "2026-11-02"
    digest = identity_hash(LibraryUser(id="100", username="2026000001", name="Test"))
    assert len(digest) == 64
    assert minutes("08:30") == 510
    res = Reservation(
        id="res-1",
        date="2026-11-02",
        begin="08:00",
        end="10:00",
        location="Main-A101-01",
        status="RESERVE",
        seat_id="s1",
        room_id="r1",
    )
    assert overlaps(res, date="2026-11-02", begin="09:00", end="11:00") is True
    assert reservation_active("RESERVE") is True
    assert reservation_active("CANCEL") is False
    matched, reason = reservation_matches(
        res,
        date="2026-11-02",
        begin="08:00",
        end="10:00",
        seat_name="01",
        seat_id="s1",
        room_id="r1",
        room_name="Main-A101",
    )
    assert isinstance(matched, bool)
    assert reason is None or isinstance(reason, str)


def test_library_protocol_signing_and_auth_fail_closed(tmp_path):
    for call in (
        lambda: signing_key(),
        lambda: sign("GET", "req-1", 1700000000),
        lambda: signed_headers("tok", "GET"),
        lambda: parse_user("{}"),
        lambda: parse_filters("{}"),
        lambda: parse_rooms("{}"),
        lambda: parse_layout("{}"),
        lambda: parse_reservations("{}"),
        lambda: local_endpoint("http://127.0.0.1:9222"),
        lambda: find_edge(),
        lambda: write_candidate(tmp_path / "cand.dpapi", "seat", "tok"),
    ):
        with pytest.raises(LibraryError) as err:
            call()
        assert err.value.code == CLOSED_SOURCE_CODE

    client = LibrarySeatClient()
    for coro in (
        client.exchange_app_token("app"),
        client.user("tok"),
        client.filters("tok"),
        client.floors("tok", "b1"),
        client.rooms("tok", "b1", "2026-11-02"),
        client.layout("tok", "r1", "2026-11-02"),
        client.start_times("tok", "s1", "2026-11-02"),
        client.end_times("tok", "s1", "2026-11-02", "t1"),
        client.reservations("tok"),
        client.settings("tok"),
        adopt_from_cdp("ws://127.0.0.1:9222/devtools/page/1"),
        browser_login(),
    ):
        with pytest.raises(LibraryError) as err:
            asyncio.run(coro)
        assert err.value.code == CLOSED_SOURCE_CODE
