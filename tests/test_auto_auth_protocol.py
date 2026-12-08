"""Closed-source fail-closed checks and local DPAPI storage tests for CAS auto-auth."""

import os

import httpx
import pytest

from upc_mcp.auto_auth.cas import (
    CasAuth,
    CasSessionStore,
    bounded_request,
    classify_login_page,
    parse_login_form,
    prepare_library_entry,
    validate_cas_url,
)
from upc_mcp.auto_auth.credentials import Binding, Credential, CredentialStore
from upc_mcp.auto_auth.errors import AutoAuthError
from upc_mcp.auto_auth.providers import (
    LibraryProvider,
    ServicePortalProvider,
    ShiguangProvider,
    TimetableProvider,
)
from upc_mcp.auto_auth.providers.base import PreparedService
from upc_mcp.auto_auth.providers.http import check_location, follow, request
from upc_mcp.errors import CLOSED_SOURCE_CODE


def test_cas_and_providers_fail_closed_without_network(monkeypatch):
    def forbidden(*_args, **_kwargs):
        raise AssertionError("No outbound network calls allowed")

    monkeypatch.setattr(httpx.Client, "send", forbidden)
    cas = CasAuth()
    binding = Binding(configured=True, generation=1, account_hash="a" * 64)
    cred = Credential(username="2026000001", password="synthetic-password", binding=binding)

    for call in (
        lambda: parse_login_form("<html></html>", "https://sso.example.test/login"),
        lambda: validate_cas_url("https://sso.example.test/login", "library"),
        lambda: bounded_request(httpx.Client(), "GET", "https://sso.example.test/"),
        lambda: prepare_library_entry(),
        lambda: CasAuth.login_url("library"),
        lambda: cas.get_ticket_at("https://sso.example.test/", "library", []),
        lambda: cas.probe("library", []),
        lambda: cas.password_login("library", cred),
        lambda: check_location("https://portal.example.test/", "portal.example.test"),
        lambda: request(httpx.Client(), "GET", "https://portal.example.test/"),
        lambda: follow(httpx.Client(), httpx.Response(200), "portal.example.test"),
    ):
        with pytest.raises(AutoAuthError) as error:
            call()
        assert error.value.code == CLOSED_SOURCE_CODE

    for provider in (
        LibraryProvider(),
        ServicePortalProvider(),
        ShiguangProvider(),
        TimetableProvider(),
    ):
        with pytest.raises(AutoAuthError) as error:
            provider.prepare()
        assert error.value.code == CLOSED_SOURCE_CODE
        with pytest.raises(AutoAuthError) as error:
            provider.establish(None, binding, PreparedService())  # type: ignore[arg-type]
        assert error.value.code == CLOSED_SOURCE_CODE

    with pytest.raises(AutoAuthError) as error:
        classify_login_page(None)  # type: ignore[arg-type]
    assert error.value.code == CLOSED_SOURCE_CODE


@pytest.mark.skipif(os.name != "nt", reason="DPAPI is Windows-only")
def test_cas_session_store_local_dpapi_round_trip(tmp_path):
    creds = CredentialStore(tmp_path)
    creds.store("synthetic-student", "synthetic-password")
    binding = creds.snapshot()
    store = CasSessionStore(tmp_path)
    cookies = [{"name": "CASTGC", "value": "SYNTHETIC", "domain": "sso.example.test", "path": "/"}]
    store.save(cookies, binding)
    loaded = store.load(binding)
    assert loaded == cookies
    store.clear()
    assert store.load(binding) is None
