"""Fail-closed placeholder for closed-sourced Shiguang CAS recovery."""

from __future__ import annotations

from typing import NoReturn

import httpx

from .errors import CLOSED_SOURCE_CODE, CLOSED_SOURCE_MESSAGE
from .shiguang import ShiguangError
from .shiguang_session import ShiguangSession


def _closed_source() -> NoReturn:
    raise ShiguangError(CLOSED_SOURCE_CODE, CLOSED_SOURCE_MESSAGE)


class ShiguangAuth:
    def __init__(self, transport: httpx.BaseTransport | None = None):
        self.transport = transport

    def recover(self, session: ShiguangSession) -> ShiguangSession:
        _closed_source()
