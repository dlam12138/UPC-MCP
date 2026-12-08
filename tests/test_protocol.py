"""Closed-source fail-closed checks for retired bill protocol."""

import asyncio

import pytest

from upc_mcp.errors import CLOSED_SOURCE_CODE, UPCError
from upc_mcp.jhzf import BillService, JhzfClient, month_form, parse_bill


def test_bill_protocol_and_service_fail_closed(session, tmp_path):
    from upc_mcp.storage import SessionStore

    with pytest.raises(UPCError) as parse_err:
        parse_bill("{}", session.account, 1)
    assert parse_err.value.code == CLOSED_SOURCE_CODE

    with pytest.raises(UPCError) as form_err:
        month_form(session, "2026-01", 1)
    assert form_err.value.code == CLOSED_SOURCE_CODE

    with pytest.raises(UPCError) as client_err:
        asyncio.run(JhzfClient().bill(session, session.seed))
    assert client_err.value.code == CLOSED_SOURCE_CODE

    with pytest.raises(UPCError) as svc_err:
        asyncio.run(BillService(SessionStore(tmp_path)).fetch())
    assert svc_err.value.code == CLOSED_SOURCE_CODE
