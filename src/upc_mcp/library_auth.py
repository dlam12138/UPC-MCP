"""Fail-closed placeholder for closed-sourced library CDP/Edge login."""

from __future__ import annotations

from pathlib import Path
from typing import NoReturn

from .errors import CLOSED_SOURCE_CODE, CLOSED_SOURCE_MESSAGE
from .library_seat import LibraryError


def _closed_source() -> NoReturn:
    raise LibraryError(CLOSED_SOURCE_CODE, CLOSED_SOURCE_MESSAGE)


def local_endpoint(value: str) -> str:
    _closed_source()


async def adopt_from_cdp(endpoint: str) -> tuple[str, str]:
    _closed_source()


def find_edge() -> str:
    _closed_source()


async def browser_login(
    endpoint: str | None = None,
    *,
    timeout_seconds: float = 180.0,
    edge_path: str | None = None,
    profile_dir: Path | None = None,
) -> tuple[str, str]:
    _closed_source()


def write_candidate(path: Path, kind: str, token: str) -> None:
    _closed_source()
