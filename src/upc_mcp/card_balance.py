"""Fail-closed campus card balance adapter for closed-sourced school interfaces."""

from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal
from typing import Any, NoReturn

import httpx

from .errors import CLOSED_SOURCE_CODE, CLOSED_SOURCE_MESSAGE

DEFAULT_TIMEOUT = httpx.Timeout(20.0, connect=10.0)
STUDENT_ID_RE = re.compile(r"^[0-9]{8,16}$")


class CardBalanceError(Exception):
    def __init__(self, code: str, message: str, details: dict[str, Any] | None = None):
        super().__init__(message)
        self.code = code
        self.details = details or {}

    def payload(self, *, balance_yuan: str | None = None) -> dict[str, Any]:
        return {
            "status": self.code,
            "source_system": "card_balance",
            "balance_yuan": balance_yuan,
            "error": {"message": str(self), **self.details},
        }


def _closed_source() -> NoReturn:
    raise CardBalanceError(CLOSED_SOURCE_CODE, CLOSED_SOURCE_MESSAGE)


def valid_student_id(value: object) -> bool:
    return isinstance(value, str) and bool(STUDENT_ID_RE.fullmatch(value.strip()))


def format_amount(value: Decimal) -> str:
    return f"{value.quantize(Decimal('0.01')):.2f}"


@dataclass(frozen=True)
class CardBalanceSnapshot:
    student_id: str
    card_balance_yuan: Decimal
    transition_balance_yuan: Decimal
    total_balance_yuan: Decimal
    lost: bool | None = None
    frozen: bool | None = None

    def public(self) -> dict[str, Any]:
        return {
            "card_balance_yuan": format_amount(self.card_balance_yuan),
            "transition_balance_yuan": format_amount(self.transition_balance_yuan),
            "total_balance_yuan": format_amount(self.total_balance_yuan),
            "lost": self.lost,
            "frozen": self.frozen,
        }


def build_form(student_id: str) -> str:
    _closed_source()


def parse_card_balance(text: str, expected_id: str) -> CardBalanceSnapshot:
    _closed_source()


class CardBalanceClient:
    """Fail-closed placeholder for closed-sourced card balance queries."""

    def __init__(
        self,
        transport: httpx.AsyncBaseTransport | None = None,
        timeout: httpx.Timeout | None = None,
    ):
        self.transport = transport
        self.timeout = timeout or DEFAULT_TIMEOUT

    async def fetch(self, student_id: str) -> CardBalanceSnapshot:
        _closed_source()
