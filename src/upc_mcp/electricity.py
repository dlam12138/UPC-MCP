"""Fail-closed Tangdaowan dorm power adapter with preserved local input validation."""

from __future__ import annotations

import html as html_lib
import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any, NoReturn

import httpx

from .errors import CLOSED_SOURCE_CODE, CLOSED_SOURCE_MESSAGE

SOURCE_SYSTEM = "electricity"
CAMPUS = "唐岛湾"
CAMPUS_ID = "tangdaowan"
MAX_BUILDING_LENGTH = 100
MAX_ROOM_LENGTH = 64
MAX_CONCURRENCY = 1
CONNECT_TIMEOUT_SECONDS = 5.0
READ_TIMEOUT_SECONDS = 15.0
MAX_RESPONSE_BYTES = 1024 * 1024
REQUEST_TIMEOUT = httpx.Timeout(
    connect=CONNECT_TIMEOUT_SECONDS,
    read=READ_TIMEOUT_SECONDS,
    write=10.0,
    pool=10.0,
)
CHINA_TIMEZONE = timezone(timedelta(hours=8), "Asia/Shanghai")
KWH_RE = re.compile(r"(?P<number>[0-9]{1,18}(?:\.[0-9]{1,12})?)\s*度\Z")
CONTROL_RE = re.compile(r"[\x00-\x1f\x7f]")

class ElectricityError(Exception):
    """Fixed, credential-free error crossing the client/service boundary."""

    def __init__(self, code: str, message: str, *, details: dict[str, Any] | None = None):
        self.code = code
        self.details = details or {}
        super().__init__(message)

    def payload(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "status": self.code,
            "source_system": SOURCE_SYSTEM,
            "campus": CAMPUS,
            "error": {"message": str(self)},
        }
        payload.update(self.details)
        return payload


def now() -> str:
    """Return a China-time timestamp without depending on the system tz database."""
    return datetime.now(CHINA_TIMEZONE).isoformat(timespec="seconds")


def _normalize_text(value: str) -> str:
    return re.sub(r"\s+", " ", html_lib.unescape(value).replace("\u00a0", " ")).strip()


def _has_control(value: str) -> bool:
    return CONTROL_RE.search(value) is not None


def _invalid(message: str) -> ElectricityError:
    return ElectricityError("schema_changed", message)


def _missing(message: str = "必须同时提供本次用户明确给出的楼号和房间号。") -> ElectricityError:
    return ElectricityError(
        "missing_input",
        message,
        details={"campus": CAMPUS, "missing": ["building", "room"], "persistence": "none"},
    )


def validate_input(building: object, room: object) -> tuple[str, str]:
    """Validate the two explicit per-call query parameters.

    Both are mandatory.  This function never supplies a default, reads a saved
    target, or derives a room from an account.  A blank value is
    ``missing_input``; an overlong or control-character value is
    ``invalid_input``.
    """
    if building is None or (isinstance(building, str) and not building.strip()):
        raise _missing()
    if room is None or (isinstance(room, str) and not room.strip()):
        raise _missing()
    missing: list[str] = []
    if not isinstance(building, str):
        raise ElectricityError(
            "invalid_input",
            "building 必须是字符串。",
            details={"campus": CAMPUS, "field": "building"},
        )
    if not isinstance(room, str):
        raise ElectricityError(
            "invalid_input",
            "room 必须是字符串。",
            details={"campus": CAMPUS, "field": "room"},
        )
    if _has_control(building):
        raise ElectricityError(
            "invalid_input",
            "building 不能包含控制字符。",
            details={"campus": CAMPUS, "field": "building"},
        )
    if _has_control(room):
        raise ElectricityError(
            "invalid_input",
            "room 不能包含控制字符。",
            details={"campus": CAMPUS, "field": "room"},
        )
    building_value = _normalize_text(building)
    room_value = _normalize_text(room)
    if not building_value:
        missing.append("building")
    if not room_value:
        missing.append("room")
    if missing:
        raise ElectricityError(
            "missing_input",
            "必须同时提供本次用户明确给出的楼号和房间号；未从账号、历史或默认宿舍猜测。",
            details={"campus": CAMPUS, "missing": missing, "persistence": "none"},
        )
    if len(building_value) > MAX_BUILDING_LENGTH or _has_control(building_value):
        raise ElectricityError(
            "invalid_input",
            f"building 必须是 1–{MAX_BUILDING_LENGTH} 个可见字符。",
            details={"campus": CAMPUS, "field": "building"},
        )
    if len(room_value) > MAX_ROOM_LENGTH or _has_control(room_value):
        raise ElectricityError(
            "invalid_input",
            f"room 必须是 1–{MAX_ROOM_LENGTH} 个可见字符。",
            details={"campus": CAMPUS, "field": "room"},
        )
    return building_value, room_value


@dataclass(frozen=True)
class BuildingOption:
    id: str
    name: str

    def public(self) -> dict[str, str]:
        return {"id": self.id, "name": self.name}


@dataclass(frozen=True)
class PowerForm:
    view_state: str
    view_state_generator: str
    event_validation: str
    buildings: tuple[BuildingOption, ...]


@dataclass(frozen=True)
class Candidate:
    system_no: str
    building: str
    room: str

    def public(self) -> dict[str, str]:
        return {
            "system_no": self.system_no,
            "building": self.building,
            "room": self.room,
        }


@dataclass(frozen=True)
class Reading:
    building: str
    room: str
    system_no: str
    kwh: Decimal

    def public(self) -> dict[str, Any]:
        return {
            "reading_kind": "remaining_electricity",
            "source_field": "当前剩余电量",
            "remaining_kwh": format_kwh(self.kwh),
            "unit": "kWh",
            "unit_label": "度",
            "is_money_balance": False,
            "money_balance": None,
            "money_balance_status": "not_provided_by_source",
            "arrears": None,
            "arrears_status": "not_provided_by_source",
            "building": self.building,
            "room": self.room,
            "system_no": self.system_no or None,
            "zero_reading": self.kwh == 0,
            "upstream_updated_at": None,
            "upstream_updated_at_status": "not_provided_by_source",
        }


@dataclass(frozen=True)
class Ambiguous:
    candidates: tuple[Candidate, ...]
    reason: str

    def public(self) -> dict[str, Any]:
        return {
            "reading_available": False,
            "candidate_count": len(self.candidates),
            "candidates": [candidate.public() for candidate in self.candidates],
            "reason": self.reason,
        }



def _closed_source() -> NoReturn:
    raise ElectricityError(CLOSED_SOURCE_CODE, CLOSED_SOURCE_MESSAGE)


def parse_form(body: str) -> PowerForm:
    _closed_source()


def parse_result(
    body: str, requested_building: str, requested_room: str
) -> Reading | Ambiguous:
    _closed_source()


def parse_kwh(raw: object) -> Decimal:
    _closed_source()


def format_kwh(value: Decimal) -> str:
    return f"{value.normalize():f}" if value == value.to_integral() else str(value.normalize())


def build_form_body(form: PowerForm, building: str, room: str) -> str:
    _closed_source()


def resolve_building(form: PowerForm, building: str) -> str:
    _closed_source()


class ElectricityClient:
    """Fail-closed placeholder for closed-sourced dorm power queries."""

    def __init__(
        self,
        transport: httpx.AsyncBaseTransport | None = None,
        timeout: httpx.Timeout | None = None,
    ):
        self.transport = transport
        self.timeout = timeout or REQUEST_TIMEOUT

    async def fetch_form(self) -> PowerForm:
        _closed_source()

    async def fetch_buildings(self) -> tuple[BuildingOption, ...]:
        _closed_source()

    async def query(self, building: object, room: object) -> Reading | Ambiguous:
        validate_input(building, room)
        _closed_source()
