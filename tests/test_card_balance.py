"""Closed-source fail-closed checks and local validation for campus card balance."""

import asyncio
from decimal import Decimal

import pytest

from upc_mcp.card_balance import (
    CardBalanceClient,
    CardBalanceError,
    CardBalanceSnapshot,
    build_form,
    format_amount,
    parse_card_balance,
    valid_student_id,
)
from upc_mcp.errors import CLOSED_SOURCE_CODE


def test_local_card_balance_helpers_and_closed_source_client():
    assert valid_student_id("2026000001")
    assert not valid_student_id("bad")
    assert format_amount(Decimal("12.3")) == "12.30"
    snapshot = CardBalanceSnapshot(
        student_id="2026000001",
        card_balance_yuan=Decimal("10.00"),
        transition_balance_yuan=Decimal("2.50"),
        total_balance_yuan=Decimal("12.50"),
    )
    assert snapshot.public()["total_balance_yuan"] == "12.50"

    with pytest.raises(CardBalanceError) as build_err:
        build_form("2026000001")
    assert build_err.value.code == CLOSED_SOURCE_CODE

    with pytest.raises(CardBalanceError) as parse_err:
        parse_card_balance("{}", "2026000001")
    assert parse_err.value.code == CLOSED_SOURCE_CODE

    with pytest.raises(CardBalanceError) as client_err:
        asyncio.run(CardBalanceClient().fetch("2026000001"))
    assert client_err.value.code == CLOSED_SOURCE_CODE
