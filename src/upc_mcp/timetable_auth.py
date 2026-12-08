"""Fail-closed placeholder for closed-sourced timetable CDP/Edge login."""

from __future__ import annotations

from pathlib import Path
from typing import NoReturn

from .errors import CLOSED_SOURCE_CODE, CLOSED_SOURCE_MESSAGE
from .timetable_protocol import TimetableCookie, TimetableError
from .timetable_store import TimetableSession


def _closed_source() -> NoReturn:
    raise TimetableError(CLOSED_SOURCE_CODE, CLOSED_SOURCE_MESSAGE)


def local_endpoint(value: str) -> str:
    _closed_source()


async def adopt_from_cdp(endpoint: str) -> TimetableSession:
    _closed_source()


def find_edge() -> str:
    _closed_source()


async def browser_login(
    endpoint: str | None = None,
    *,
    timeout_seconds: float = 180.0,
    edge_path: str | None = None,
    profile_dir: Path | None = None,
) -> TimetableSession:
    _closed_source()


def write_candidate(path: Path, cookies: list[TimetableCookie]) -> None:
    _closed_source()
