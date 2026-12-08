"""Fail-closed Shiguang adapter stub for closed-sourced school interfaces."""

from __future__ import annotations

from typing import NoReturn

import httpx

from .errors import CLOSED_SOURCE_CODE, CLOSED_SOURCE_MESSAGE

MAX_HTML_BYTES = 3_000_000
MAX_JSON_BYTES = 200_000
MAX_KEYWORD = 40
DEFAULT_TIMEOUT = httpx.Timeout(20.0, connect=10.0)


class ShiguangError(Exception):
    """Fixed, credential-free error crossing the adapter/service boundary."""

    def __init__(self, code: str, message: str, details: dict | None = None):
        self.code = code
        self.details = details or {}
        super().__init__(message)

    def payload(self) -> dict:
        return {
            "status": self.code,
            "source_system": "shiguang",
            **self.details,
            "error": {"message": str(self)},
        }


def _closed_source() -> NoReturn:
    raise ShiguangError(CLOSED_SOURCE_CODE, CLOSED_SOURCE_MESSAGE)


def parse_activity_list(text: str, page: int) -> dict:
    _closed_source()


def parse_detail(text: str) -> dict:
    _closed_source()


def parse_report_credits(text: str) -> dict:
    _closed_source()


def parse_report_records(data: dict) -> dict:
    _closed_source()


def parse_registration_preview(
    text: str, activity_id: str, kind: str, invite_code: str | None = None
) -> dict:
    _closed_source()


def parse_registration_response(data: dict, invite: bool) -> dict:
    _closed_source()


class ShiguangClient:
    """Fail-closed placeholder for closed-sourced Shiguang client."""

    def __init__(
        self,
        client: httpx.Client,
        base_url: str = "",
        timeout: httpx.Timeout | None = None,
    ):
        self.client = client
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout or DEFAULT_TIMEOUT

    def registration_preview(self, activity_id: str, kind: str) -> dict:
        _closed_source()

    def register_activity(
        self,
        activity_id: str,
        kind: str = "activity",
        *,
        invite_code: str | None = None,
        reason: str | None = None,
    ) -> dict:
        _closed_source()

    def credits(self) -> dict:
        _closed_source()

    def report_card(self) -> dict:
        _closed_source()

    def activities(
        self,
        page: int = 1,
        *,
        keyword: str | None = None,
        online_type: str | None = None,
        base_type: str | None = None,
    ) -> dict:
        _closed_source()

    def activity_detail(self, activity_id: str, kind: str = "activity") -> dict:
        _closed_source()

    def my_participations(self, page: int = 1) -> dict:
        _closed_source()
