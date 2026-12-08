"""Fail-closed timetable adapter stub for closed-sourced school interfaces."""

from __future__ import annotations

import datetime as dt
import hashlib
import re
import time
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any, Literal, NoReturn

import httpx
from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator

from .errors import CLOSED_SOURCE_CODE, CLOSED_SOURCE_MESSAGE

ISO_WEEKDAY_LABELS = ("周一", "周二", "周三", "周四", "周五", "周六", "周日")
MAX_WEEKS = 30
MAX_PERIOD = 14
MAX_RESPONSE_BYTES = 2 * 1024 * 1024
DEFAULT_TIMEOUT = httpx.Timeout(connect=5.0, read=15.0, write=15.0, pool=5.0)
TERM_LABELS = {"1": "秋季", "2": "春季", "3": "夏季"}
_COOKIE_NAME = re.compile(r"^[!#$%&'*+\-.^_`|~0-9A-Za-z]+$")
_COOKIE_VALUE = re.compile(r"^[\x21-\x7e]*$")

class TimetableError(Exception):
    """Fixed, credential-free error that may cross the CLI/MCP boundary."""

    def __init__(self, code: str, message: str, *, action: str | None = None):
        self.code = code
        self.action = action
        super().__init__(message)

    def payload(self) -> dict:
        payload = {
            "status": self.code,
            "source_system": "timetable",
            "session_ref": "self",
            "error": {"message": str(self)},
        }
        if self.action:
            payload["error"]["action"] = self.action
        return payload


class TimetableCookie(BaseModel):
    """A browser cookie with its original scope attributes."""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=256)
    value: SecretStr
    domain: str = Field(min_length=1, max_length=253)
    path: str = Field(default="/", min_length=1, max_length=1024)
    secure: bool = False
    http_only: bool = False
    same_site: Literal["Strict", "Lax", "None"] | None = None
    expires_at: float | None = None

    @field_validator("name")
    @classmethod
    def _valid_name(cls, value: str) -> str:
        if not _COOKIE_NAME.fullmatch(value):
            raise ValueError("invalid cookie name")
        return value

    @field_validator("value")
    @classmethod
    def _valid_value(cls, value: SecretStr) -> SecretStr:
        raw = value.get_secret_value()
        if len(raw) > 4096 or not _COOKIE_VALUE.fullmatch(raw):
            raise ValueError("invalid cookie value")
        return value

    @field_validator("domain")
    @classmethod
    def _valid_domain(cls, value: str) -> str:
        domain = value.strip().lower().rstrip(".")
        if (
            not domain
            or domain.startswith(".")
            and domain == "."
            or any(ch.isspace() or ord(ch) < 32 for ch in domain)
        ):
            raise ValueError("invalid cookie domain")
        base = domain.lstrip(".")
        if "." not in base:
            raise ValueError("invalid cookie domain")
        return domain

    @field_validator("path")
    @classmethod
    def _valid_path(cls, value: str) -> str:
        if not value.startswith("/") or any(ch in value for ch in "\r\n\x00"):
            raise ValueError("invalid cookie path")
        return value

    def matches(self, host: str, path: str, *, secure: bool) -> bool:
        host = host.lower().rstrip(".")
        domain = self.domain.lower().lstrip(".")
        if host != domain and not host.endswith("." + domain):
            return False
        if self.secure and not secure:
            return False
        if not self._path_matches(path):
            return False
        if self.expires_at is not None and self.expires_at <= time.time():
            return False
        return True

    def _path_matches(self, request_path: str) -> bool:
        if self.path == "/":
            return True
        if request_path == self.path:
            return True
        if not request_path.startswith(self.path):
            return False
        # RFC 6265 path-match: /site must not match /sitefoo.
        return self.path.endswith("/") or request_path[len(self.path)] == "/"

    def header_value(self) -> str:
        return f"{self.name}={self.value.get_secret_value()}"

    def secret_payload(self) -> dict:
        return {
            "name": self.name,
            "value": self.value.get_secret_value(),
            "domain": self.domain,
            "path": self.path,
            "secure": self.secure,
            "http_only": self.http_only,
            "same_site": self.same_site,
            "expires_at": self.expires_at,
        }


@dataclass(frozen=True)
class TimetableTerm:
    year: str
    term: str
    startday: dt.date
    total_weeks: int
    id: str | None
    label: str

    def public(self) -> dict:
        return {
            "year": self.year,
            "term": self.term,
            "label": self.label,
            "startday": self.startday.isoformat(),
            "total_weeks": self.total_weeks,
            "id": self.id,
        }


@dataclass(frozen=True)
class TimetableIndex:
    terms: tuple[TimetableTerm, ...]
    current_year: str | None
    current_term: str | None
    current_week: int | None
    current_weekdays: tuple[dt.date, ...] | None
    current_weekday: int | None

    def find(self, year: str, term: str) -> TimetableTerm | None:
        return next((item for item in self.terms if item.year == year and item.term == term), None)

    def current(self) -> TimetableTerm | None:
        if self.current_year is None or self.current_term is None:
            return None
        return self.find(self.current_year, self.current_term)


@dataclass(frozen=True)
class TimetableMeeting:
    course_name: str
    weekday: int
    start_period: int
    end_period: int
    periods: tuple[int, ...]
    source_periods: tuple[int, ...]
    weeks: tuple[int, ...]
    week_label: str
    teacher: str | None
    location: str | None
    course_id: str | None
    week_type: str | None
    order: int | None
    total_length: int | None
    lessons: str | None
    course_time: str | None
    sections_source: str
    credit: str | None = None
    course_type: str | None = None
    course_hour: str | None = None
    exam_type: str | None = None

    def public(self, day: dt.date) -> dict:
        instance_key = "|".join(
            [
                self.course_id or "",
                self.course_name,
                day.isoformat(),
                f"{self.start_period}-{self.end_period}",
                str(self.order if self.order is not None else ""),
                self.teacher or "",
                self.location or "",
            ]
        )
        return {
            "date": day.isoformat(),
            "weekday": self.weekday,
            "weekday_label": ISO_WEEKDAY_LABELS[self.weekday - 1],
            "teaching_day_index": day.isoweekday() % 7 + 1,
            "instance_id": hashlib.sha256(instance_key.encode("utf-8")).hexdigest()[:16],
            "course_name": self.course_name,
            "teacher": self.teacher,
            "location": self.location,
            "course_id": self.course_id,
            "periods": list(self.periods),
            "source_periods": list(self.source_periods),
            "start_period": self.start_period,
            "end_period": self.end_period,
            "weeks": list(self.weeks),
            "week_label": self.week_label,
            "week_type": self.week_type,
            "order": self.order,
            "total_length": self.total_length,
            "lessons": self.lessons,
            "course_time": self.course_time,
            "time_range": self.course_time,
            "sections_source": self.sections_source,
            "credit": self.credit,
            "course_type": self.course_type,
            "course_hour": self.course_hour,
            "exam_type": self.exam_type,
        }


@dataclass(frozen=True)
class TimetableWeek:
    term: TimetableTerm
    week: int
    dates: tuple[dt.date, ...]
    meetings: tuple[TimetableMeeting, ...]

    @property
    def empty(self) -> bool:
        return not self.meetings



def _closed_source() -> NoReturn:
    raise TimetableError(CLOSED_SOURCE_CODE, CLOSED_SOURCE_MESSAGE)


def parse_index(payload: Any) -> TimetableIndex:
    _closed_source()


def parse_week(payload: Any, term: TimetableTerm, week: int) -> TimetableWeek:
    _closed_source()


class TimetableClient:
    """Fail-closed placeholder for closed-sourced timetable queries."""

    def __init__(
        self,
        cookies: Sequence[TimetableCookie],
        *,
        transport: httpx.AsyncBaseTransport | None = None,
        timeout: httpx.Timeout | None = None,
        max_bytes: int = MAX_RESPONSE_BYTES,
    ):
        self.cookies = tuple(cookies)
        self.transport = transport
        self.timeout = timeout or DEFAULT_TIMEOUT
        self.max_bytes = max_bytes

    async def get_index(self) -> TimetableIndex:
        _closed_source()

    async def get_week(self, term: TimetableTerm, week: int) -> TimetableWeek:
        _closed_source()
