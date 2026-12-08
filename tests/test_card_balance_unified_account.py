"""Synthetic accounts and fail-closed client/unified-account isolation tests."""

import asyncio
import json
from decimal import Decimal

import httpx
import pytest

from upc_mcp.auto_auth.credentials import CredentialStore
from upc_mcp.card_balance import CardBalanceClient, CardBalanceError, CardBalanceSnapshot
from upc_mcp.card_balance_profile import CardBalanceStore
from upc_mcp.card_balance_service import CardBalanceService
from upc_mcp.errors import CLOSED_SOURCE_CODE
from upc_mcp.settings_ui import SettingsApplication

A = "0000000000"
B = "1111111111"
PASSWORD = "synthetic-password-only"


def make_service(tmp_path):
    credentials = CredentialStore(tmp_path / "auto-auth")
    service = CardBalanceService(
        CardBalanceStore(tmp_path),
        CardBalanceClient(),
        credentials=credentials,
    )
    return service, credentials


def test_settings_account_queries_balance_fail_closed_and_protects_secrets(tmp_path, monkeypatch):
    def forbidden(*_args, **_kwargs):
        raise AssertionError("No outbound HTTP requests allowed")

    monkeypatch.setattr(httpx.AsyncClient, "send", forbidden)
    app = SettingsApplication(tmp_path)
    app.save(
        {
            "username": A,
            "password": PASSWORD,
            "password_confirm": PASSWORD,
            "expected_generation": 0,
        }
    )
    service, credentials = make_service(tmp_path)
    with pytest.raises(CardBalanceError) as error:
        asyncio.run(service.query())
    assert error.value.code == CLOSED_SOURCE_CODE
    assert service.status()["profile"]["source"] == "unified_account"
    assert PASSWORD not in json.dumps(service.status())
    assert not service.store.path.exists()
    assert credentials.snapshot().configured


def test_rebind_overrides_old_standalone_profile_and_clear_never_restores_it(tmp_path, monkeypatch):
    seen = []
    service, credentials = make_service(tmp_path)
    service.configure(A)
    credentials.store(B, PASSWORD)

    async def fake_fetch(student_id: str) -> CardBalanceSnapshot:
        seen.append(student_id)
        return CardBalanceSnapshot(
            student_id=student_id,
            card_balance_yuan=Decimal("12.00"),
            transition_balance_yuan=Decimal("0.00"),
            total_balance_yuan=Decimal("12.00"),
        )

    monkeypatch.setattr(service.client, "fetch", fake_fetch)
    asyncio.run(service.query())
    assert seen == [B]
    with pytest.raises(CardBalanceError, match="余额学号跟随统一账号"):
        service.configure(A)
    credentials.clear()
    with pytest.raises(CardBalanceError) as error:
        asyncio.run(service.query())
    assert error.value.code == "not_configured"
    assert len(seen) == 1


@pytest.mark.parametrize("change", ["clear", "rebind", "password"])
def test_credential_change_during_query_discards_result(tmp_path, change, monkeypatch):
    service, credentials = make_service(tmp_path)
    credentials.store(A, PASSWORD)

    async def fake_fetch(student_id: str) -> CardBalanceSnapshot:
        if change == "clear":
            credentials.clear()
        else:
            credentials.store(B if change == "rebind" else A, PASSWORD + "2")
        return CardBalanceSnapshot(
            student_id=student_id,
            card_balance_yuan=Decimal("12.00"),
            transition_balance_yuan=Decimal("0.00"),
            total_balance_yuan=Decimal("12.00"),
        )

    monkeypatch.setattr(service.client, "fetch", fake_fetch)
    with pytest.raises(CardBalanceError) as error:
        asyncio.run(service.query())
    assert error.value.code == "profile_changed"


def test_invalid_unified_account_does_not_fallback_or_request(tmp_path):
    service, credentials = make_service(tmp_path)
    service.configure(A)
    credentials.store("synthetic-nonstudent", PASSWORD)
    with pytest.raises(CardBalanceError) as error:
        asyncio.run(service.query())
    assert error.value.code == "invalid_student_id"


def test_new_unified_account_during_legacy_query_discards_old_result(tmp_path, monkeypatch):
    service, credentials = make_service(tmp_path)
    service.configure(A)

    async def fake_fetch(student_id: str) -> CardBalanceSnapshot:
        credentials.store(B, PASSWORD)
        return CardBalanceSnapshot(
            student_id=student_id,
            card_balance_yuan=Decimal("12.00"),
            transition_balance_yuan=Decimal("0.00"),
            total_balance_yuan=Decimal("12.00"),
        )

    monkeypatch.setattr(service.client, "fetch", fake_fetch)
    with pytest.raises(CardBalanceError) as error:
        asyncio.run(service.query())
    assert error.value.code == "profile_changed"


def test_unreadable_unified_credentials_never_fallback(tmp_path):
    service, credentials = make_service(tmp_path)
    service.configure(A)
    credentials.store(B, PASSWORD)
    credentials.path.write_bytes(b"invalid encrypted credential")
    with pytest.raises(CardBalanceError) as error:
        asyncio.run(service.query())
    assert error.value.code == "local_error"
