"""Closed-source fail-closed checks and local cookie validation for timetable."""

import asyncio
import datetime as dt

import pytest
from pydantic import SecretStr

from upc_mcp.errors import CLOSED_SOURCE_CODE
from upc_mcp.timetable_protocol import (
    TimetableClient,
    TimetableCookie,
    TimetableError,
    TimetableIndex,
    TimetableTerm,
    parse_index,
    parse_week,
)


def _sample_term() -> TimetableTerm:
    return TimetableTerm(
        year="2026-2027",
        term="1",
        startday=dt.date(2026, 9, 7),
        total_weeks=18,
        id="2026-2027-1",
        label="秋季",
    )


def test_timetable_cookie_and_term_models():
    cookie = TimetableCookie(
        name="SESSION",
        value=SecretStr("SYNTHETIC"),
        domain="portal.example.test",
        path="/timetable/",
        secure=True,
        http_only=True,
    )
    assert cookie.matches("portal.example.test", "/timetable/index", secure=True)
    assert not cookie.matches("portal.example.test", "/other", secure=True)
    assert not cookie.matches("portal.example.test", "/timetable/index", secure=False)

    term = _sample_term()
    idx = TimetableIndex(
        terms=(term,),
        current_year="2026-2027",
        current_term="1",
        current_week=1,
        current_weekdays=tuple(dt.date(2026, 9, 7) + dt.timedelta(days=i) for i in range(7)),
        current_weekday=1,
    )
    assert idx.current() == term
    assert idx.find("2026-2027", "1") == term


def test_timetable_protocol_and_client_fail_closed():
    term = _sample_term()
    with pytest.raises(TimetableError) as idx_err:
        parse_index({})
    assert idx_err.value.code == CLOSED_SOURCE_CODE

    with pytest.raises(TimetableError) as wk_err:
        parse_week({}, term, 1)
    assert wk_err.value.code == CLOSED_SOURCE_CODE

    client = TimetableClient([])
    for coro in (client.get_index(), client.get_week(term, 1)):
        with pytest.raises(TimetableError) as client_err:
            asyncio.run(coro)
        assert client_err.value.code == CLOSED_SOURCE_CODE
