"""Fail-closed placeholder for retired school bill adoption helpers."""

from __future__ import annotations

from pathlib import Path
from typing import NoReturn

from .errors import CLOSED_SOURCE_CODE, CLOSED_SOURCE_MESSAGE, UPCError
from .jhzf import JhzfClient
from .models import Session
from .storage import SessionStore


def _closed_source() -> NoReturn:
    raise UPCError(CLOSED_SOURCE_CODE, CLOSED_SOURCE_MESSAGE)


def candidate(
    directory: Path, cookies: list[dict], seed: dict[str, str], body: str, origin: str = ""
) -> Path:
    _closed_source()


def from_recording(path: Path) -> Session:
    _closed_source()


async def adopt(
    session: Session, store: SessionStore, client: JhzfClient | None = None
) -> dict:
    _closed_source()
