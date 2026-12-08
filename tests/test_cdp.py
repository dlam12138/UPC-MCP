"""Closed-source fail-closed checks for retired CDP capture."""

import asyncio

import pytest

from upc_mcp.cdp import capture, local_endpoint, resolve_ws
from upc_mcp.errors import CLOSED_SOURCE_CODE, UPCError


def test_cdp_helpers_fail_closed():
    with pytest.raises(UPCError) as endpoint_err:
        local_endpoint("ws://127.0.0.1:9222")
    assert endpoint_err.value.code == CLOSED_SOURCE_CODE

    with pytest.raises(UPCError) as ws_err:
        asyncio.run(resolve_ws("http://127.0.0.1:9222"))
    assert ws_err.value.code == CLOSED_SOURCE_CODE

    with pytest.raises(UPCError) as cap_err:
        asyncio.run(capture("ws://127.0.0.1:9222/devtools/page/1"))
    assert cap_err.value.code == CLOSED_SOURCE_CODE
