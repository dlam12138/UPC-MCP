"""Fail-closed placeholder for closed-sourced CDP session capture."""

from __future__ import annotations

from typing import NoReturn

from .errors import CLOSED_SOURCE_CODE, CLOSED_SOURCE_MESSAGE, UPCError


def _closed_source() -> NoReturn:
    raise UPCError(CLOSED_SOURCE_CODE, CLOSED_SOURCE_MESSAGE)


def local_endpoint(value: str, schemes: tuple[str, ...] = ("http", "ws")) -> str:
    _closed_source()


async def resolve_ws(endpoint: str) -> str:
    _closed_source()


async def capture(endpoint: str, window_seconds: int = 180):
    _closed_source()
