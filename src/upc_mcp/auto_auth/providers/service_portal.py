"""Fail-closed service portal provider stub for closed-sourced school interfaces."""

from __future__ import annotations

from typing import NoReturn

import httpx

from ...errors import CLOSED_SOURCE_CODE, CLOSED_SOURCE_MESSAGE
from ..cas import CasTicket
from ..credentials import Binding
from ..errors import AutoAuthError
from .base import PreparedService


def _closed_source() -> NoReturn:
    raise AutoAuthError(CLOSED_SOURCE_CODE, CLOSED_SOURCE_MESSAGE)


class ServicePortalProvider:
    system = "service_portal"

    def __init__(self, transport: httpx.BaseTransport | None = None, timeout: float = 10.0):
        self.transport = transport
        self.timeout = timeout

    def prepare(self) -> PreparedService:
        _closed_source()

    def establish(
        self, ticket: CasTicket, binding: Binding, prepared: PreparedService
    ):
        _closed_source()
