"""Closed-source fail-closed checks for e-station service portal adapter."""

import asyncio

import pytest

from upc_mcp.errors import CLOSED_SOURCE_CODE
from upc_mcp.service_portal_protocol import (
    ServicePortalClient,
    ServicePortalError,
    parse_applications,
    parse_catalog,
    parse_envelope,
    parse_guide,
    parse_search,
    parse_todo,
)
from upc_mcp.service_portal_service import ServicePortalService
from upc_mcp.service_portal_store import ServicePortalStore


def test_service_portal_protocol_fails_closed():
    client = ServicePortalClient()
    for call in (
        lambda: parse_envelope(b"{}"),
        lambda: parse_catalog({}),
        lambda: parse_search({}, page=1, page_size=20),
        lambda: parse_guide({}, 1, department=None),
        lambda: parse_todo({}, None, page=1, page_size=20),
        lambda: parse_applications({}, None, page=1, page_size=20),
        lambda: client.search(keyword=None, page=1, page_size=20),
        lambda: client.catalog(),
        lambda: client.catalog_search(keyword=None, page=1, page_size=20),
        lambda: client.guide(1, department=None),
        lambda: client.todos(),
        lambda: client.applications(),
        lambda: client.verify(),
    ):
        with pytest.raises(ServicePortalError) as err:
            call()
        assert err.value.code == CLOSED_SOURCE_CODE
        assert err.value.payload()["status"] == CLOSED_SOURCE_CODE


def test_service_portal_service_anonymous_routes_also_fail_closed(tmp_path):
    service = ServicePortalService(ServicePortalStore(tmp_path))
    with pytest.raises(ServicePortalError) as search_err:
        asyncio.run(service.search(keyword="card"))
    assert search_err.value.code == CLOSED_SOURCE_CODE

    with pytest.raises(ServicePortalError) as guide_err:
        asyncio.run(service.guide(service_id=101))
    assert guide_err.value.code == CLOSED_SOURCE_CODE
