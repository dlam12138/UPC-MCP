"""Fail-closed transport stub for closed-sourced service auth providers."""

from __future__ import annotations

from contextlib import contextmanager
from typing import NoReturn

import httpx

from ...errors import CLOSED_SOURCE_CODE, CLOSED_SOURCE_MESSAGE
from ..errors import AutoAuthError


def _closed_source() -> NoReturn:
    raise AutoAuthError(CLOSED_SOURCE_CODE, CLOSED_SOURCE_MESSAGE)


@contextmanager
def protocol_errors(_function=None):
    try:
        yield
    except AutoAuthError:
        raise
    except Exception:
        _closed_source()


def client(
    cookies: list[dict] | None = None,
    transport: httpx.BaseTransport | None = None,
    timeout: float = 10.0,
) -> httpx.Client:
    return httpx.Client(transport=transport, timeout=timeout, follow_redirects=False)


def check_location(url: str, host: str, *, allow_http: bool = False) -> str:
    _closed_source()


def request(http: httpx.Client, method: str, url: str, **kwargs) -> httpx.Response:
    _closed_source()


def follow(
    http: httpx.Client,
    first: httpx.Response,
    host: str,
    *,
    allow_http: bool = False,
    max_hops: int = 4,
) -> httpx.Response:
    _closed_source()


def service_cookies(http: httpx.Client, domain: str) -> list[dict]:
    return []
