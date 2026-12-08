"""Local DPAPI session persistence checks and fail-closed retired bill checks."""

import asyncio

import pytest
from conftest import STUDENT

from upc_mcp.auth import adopt, candidate, from_recording
from upc_mcp.errors import CLOSED_SOURCE_CODE, UPCError
from upc_mcp.jhzf import BillService, JhzfClient
from upc_mcp.storage import SessionStore


def test_dpapi_round_trip_and_clear_does_not_restore_old_session(tmp_path, session):
    store = SessionStore(tmp_path)
    store.replace(session)
    encrypted = store.path.read_bytes()
    assert session.cookie.get_secret_value().encode() not in encrypted
    assert STUDENT.encode() not in encrypted
    assert store.load().cookie.get_secret_value() == session.cookie.get_secret_value()
    store.clear()
    with pytest.raises(UPCError):
        store.finish(session.revision)
    assert store.load() is None


def test_rebinding_rejects_old_revision(tmp_path, session):
    store = SessionStore(tmp_path)
    store.replace(session)
    replacement = session.model_copy(update={"revision": "new-binding"})
    store.replace(replacement)
    with pytest.raises(UPCError):
        store.finish(session.revision)
    assert store.load().revision == "new-binding"


def test_retired_bill_adoption_and_client_fail_closed(tmp_path, session):
    store = SessionStore(tmp_path)
    for call in (
        lambda: candidate(tmp_path, [], {}, "{}"),
        lambda: from_recording(tmp_path / "missing.json"),
        lambda: asyncio.run(adopt(session, store)),
        lambda: asyncio.run(JhzfClient().bill(session, session.seed)),
        lambda: asyncio.run(BillService(store).fetch()),
    ):
        with pytest.raises(UPCError) as error:
            call()
        assert error.value.code == CLOSED_SOURCE_CODE
