"""Closed-source fail-closed checks for Shiguang adapter."""

import httpx
import pytest

from upc_mcp.errors import CLOSED_SOURCE_CODE
from upc_mcp.shiguang import (
    MAX_HTML_BYTES,
    ShiguangClient,
    ShiguangError,
    parse_activity_list,
    parse_detail,
    parse_registration_preview,
    parse_registration_response,
    parse_report_credits,
    parse_report_records,
)
from upc_mcp.shiguang_auth import ShiguangAuth


def test_shiguang_parsers_client_and_auth_fail_closed(monkeypatch):
    assert MAX_HTML_BYTES == 3_000_000

    def forbidden(*_args, **_kwargs):
        raise AssertionError("No outbound HTTP requests allowed")

    monkeypatch.setattr(httpx.Client, "send", forbidden)
    client = ShiguangClient(httpx.Client())
    auth = ShiguangAuth()

    for call in (
        lambda: parse_activity_list("<html></html>", 1),
        lambda: parse_detail("<html></html>"),
        lambda: parse_report_credits("<html></html>"),
        lambda: parse_report_records({}),
        lambda: parse_registration_preview("<html></html>", "1", "activity"),
        lambda: parse_registration_response({}, invite=False),
        lambda: client.activities(),
        lambda: client.activity_detail("1"),
        lambda: client.my_participations(),
        lambda: client.credits(),
        lambda: client.report_card(),
        lambda: client.registration_preview("1", "activity"),
        lambda: client.register_activity("1"),
        lambda: auth.recover(None),  # type: ignore[arg-type]
    ):
        with pytest.raises(ShiguangError) as err:
            call()
        assert err.value.code == CLOSED_SOURCE_CODE
