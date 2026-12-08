"""Closed-source fail-closed checks for service portal CAS auto-auth."""

import pytest

from upc_mcp.auto_auth.cas import CasSessionStore, CasTicket
from upc_mcp.auto_auth.credentials import Binding, CredentialStore
from upc_mcp.auto_auth.errors import AutoAuthError
from upc_mcp.auto_auth.providers.base import PreparedService
from upc_mcp.auto_auth.providers.service_portal import ServicePortalProvider
from upc_mcp.errors import CLOSED_SOURCE_CODE


def test_service_portal_provider_fails_closed(tmp_path):
    provider = ServicePortalProvider()
    with pytest.raises(AutoAuthError) as prep_err:
        provider.prepare()
    assert prep_err.value.code == CLOSED_SOURCE_CODE

    binding = CredentialStore(tmp_path).snapshot()
    ticket = CasTicket(
        system="service_portal",
        url="https://portal.example.test/?ticket=ST-1",
        ticket_len=4,
    )
    with pytest.raises(AutoAuthError) as est_err:
        provider.establish(ticket, binding, PreparedService())
    assert est_err.value.code == CLOSED_SOURCE_CODE
    assert isinstance(CasSessionStore(tmp_path), CasSessionStore)
    assert isinstance(Binding(configured=False, generation=0, account_hash=None), Binding)
