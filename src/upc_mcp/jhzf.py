"""Fail-closed placeholder for retired and closed-sourced bill protocol."""

from __future__ import annotations

from typing import NoReturn

import httpx

from .errors import CLOSED_SOURCE_CODE, CLOSED_SOURCE_MESSAGE, UPCError
from .models import Session
from .storage import SessionStore


def _closed_source() -> NoReturn:
    raise UPCError(CLOSED_SOURCE_CODE, CLOSED_SOURCE_MESSAGE)


def integer(value, *, signed: bool = False) -> int:
    _closed_source()


def parse_bill(text: str, account: str, page: int) -> dict:
    _closed_source()


def month_form(session: Session, month: str | None, page: int) -> tuple[str, dict[str, str]]:
    _closed_source()


class JhzfClient:
    """Fail-closed placeholder for retired school bill client."""

    def __init__(self, transport: httpx.AsyncBaseTransport | None = None, timeout=None):
        self.transport = transport
        self.timeout = timeout

    async def bill(
        self, session: Session, form_data: dict[str, str] | None = None, *, page: int = 1
    ) -> dict:
        _closed_source()


class BillService:
    """Fail-closed placeholder for retired bill service."""

    def __init__(self, store: SessionStore, client: JhzfClient | None = None):
        self.store = store
        self.client = client or JhzfClient()

    async def fetch(self, month: str | None = None, page: int = 1) -> dict:
        _closed_source()
