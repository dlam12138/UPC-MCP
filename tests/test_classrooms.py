"""Closed-source fail-closed checks and local query validation for classrooms."""

import asyncio
from datetime import date as Date

import httpx
import pytest

from upc_mcp.classroom_service import ClassroomService
from upc_mcp.classrooms import (
    ClassroomError,
    ClassroomQuery,
    FreeClassroomClient,
    build_detail_form,
    build_form,
    is_reserved_name,
    parse_detail,
    parse_response,
)
from upc_mcp.errors import CLOSED_SOURCE_CODE


def test_classroom_query_validation_and_reserved_markers():
    query = ClassroomQuery.create(campus="唐岛湾", date="2026-11-02", periods=[1, 2])
    assert query.campus == "唐岛湾校区"
    assert query.periods == (1, 2)
    assert is_reserved_name("研究生专用教室101")
    assert not is_reserved_name("南教101")

    with pytest.raises(ClassroomError) as campus_err:
        ClassroomQuery.create(campus="invalid", date="2026-11-02", periods=[1])
    assert campus_err.value.code == "invalid_campus"

    with pytest.raises(ClassroomError) as period13_err:
        ClassroomQuery.create(campus="古镇口", date="2026-11-02", periods=[13])
    assert period13_err.value.code == "unsupported_period"


def test_classrooms_client_and_service_fail_closed_without_network(monkeypatch):
    def forbidden(*_args, **_kwargs):
        raise AssertionError("No outbound HTTP requests allowed")

    monkeypatch.setattr(httpx.AsyncClient, "send", forbidden)
    query = ClassroomQuery.create(campus="古镇口", date="2026-11-02", periods=[3, 4])

    for call in (
        lambda: build_form(query),
        lambda: build_detail_form("R-1", Date(2026, 11, 2)),
        lambda: parse_response(b"{}", query),
        lambda: parse_detail(b"{}", query, "R-1"),
    ):
        with pytest.raises(ClassroomError) as err:
            call()
        assert err.value.code == CLOSED_SOURCE_CODE

    client = FreeClassroomClient()
    with pytest.raises(ClassroomError) as fetch_err:
        asyncio.run(client.fetch(query))
    assert fetch_err.value.code == CLOSED_SOURCE_CODE

    with pytest.raises(ClassroomError) as detail_err:
        asyncio.run(client.fetch_details(query, ["R-1"]))
    assert detail_err.value.code == CLOSED_SOURCE_CODE

    service = ClassroomService()
    with pytest.raises(ClassroomError) as svc_err:
        asyncio.run(service.query_scope(campus="古镇口", date="2026-11-02", periods=[1]))
    assert svc_err.value.code == CLOSED_SOURCE_CODE
