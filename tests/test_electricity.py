"""Closed-source fail-closed checks and local validation for Tangdaowan dorm power."""

import asyncio

import httpx
import pytest

from upc_mcp.electricity import (
    ElectricityClient,
    ElectricityError,
    build_form_body,
    parse_form,
    parse_kwh,
    parse_result,
    resolve_building,
    validate_input,
)
from upc_mcp.electricity_service import ElectricityService
from upc_mcp.errors import CLOSED_SOURCE_CODE


def test_electricity_local_input_validation():
    assert validate_input("6号楼", "101") == ("6号楼", "101")
    for bad in (("", "101"), ("   ", "101"), ("6号楼", ""), ("x" * 101, "101"), ("6号楼\n", "101")):
        with pytest.raises(ElectricityError):
            validate_input(*bad)


def test_electricity_client_and_service_fail_closed_without_network(monkeypatch):
    def forbidden(*_args, **_kwargs):
        raise AssertionError("No outbound HTTP requests allowed")

    monkeypatch.setattr(httpx.AsyncClient, "send", forbidden)

    for call in (
        lambda: parse_form("<html></html>"),
        lambda: parse_result("<html></html>", "6号楼", "101"),
        lambda: parse_kwh("12.3度"),
        lambda: build_form_body(None, "6号楼", "101"),  # type: ignore[arg-type]
        lambda: resolve_building(None, "6号楼"),  # type: ignore[arg-type]
    ):
        with pytest.raises(ElectricityError) as err:
            call()
        assert err.value.code == CLOSED_SOURCE_CODE

    client = ElectricityClient()
    for coro in (client.fetch_form(), client.fetch_buildings(), client.query("6号楼", "101")):
        with pytest.raises(ElectricityError) as err:
            asyncio.run(coro)
        assert err.value.code == CLOSED_SOURCE_CODE

    service = ElectricityService()
    with pytest.raises(ElectricityError) as bld_err:
        asyncio.run(service.buildings())
    assert bld_err.value.code == CLOSED_SOURCE_CODE

    with pytest.raises(ElectricityError) as q_err:
        asyncio.run(service.query("6号楼", "101"))
    assert q_err.value.code == CLOSED_SOURCE_CODE
