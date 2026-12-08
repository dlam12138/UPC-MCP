"""Fail-closed library seat adapter stub for closed-sourced school interfaces."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from datetime import date as Date
from typing import Any, Literal, NoReturn

import httpx

from .errors import CLOSED_SOURCE_CODE, CLOSED_SOURCE_MESSAGE

DEFAULT_TIMEOUT = httpx.Timeout(20.0, connect=10.0)
MAX_RESPONSE_BYTES = 2 * 1024 * 1024
MAX_CONCURRENCY = 4
SAFE_ID = re.compile(r"^[A-Za-z0-9._~-]{1,128}$")
DATE_RE = re.compile(r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")
ACTIVE_RESERVATION_STATUS = {"RESERVE", "CHECK_IN", "AWAY"}
TERMINAL_RESERVATION_STATUS = {"COMPLETE", "INCOMPLETE", "MISS", "CANCEL", "STOP"}

class LibraryError(Exception):
    """Fixed, credential-free error crossing the service/CLI/MCP boundary."""

    def __init__(self, code: str, message: str, *, details: dict[str, Any] | None = None):
        self.code = code
        self.details = details or {}
        super().__init__(message)

    def payload(self) -> dict:
        payload = {
            "status": self.code,
            "source_system": "library",
            "error": {"message": str(self)},
        }
        if self.details:
            payload["error"].update(self.details)
        return payload



def _closed_source() -> NoReturn:
    raise LibraryError(CLOSED_SOURCE_CODE, CLOSED_SOURCE_MESSAGE)


def signing_key() -> bytes:
    _closed_source()


def sign(method: str, request_id: str, timestamp: int, key: bytes | None = None) -> str:
    _closed_source()


def signed_headers(
    token: str | None,
    method: str,
    *,
    request_id: str | None = None,
    timestamp: int | None = None,
) -> dict[str, str]:
    _closed_source()

def safe_id(value: str, field: str) -> str:
    if (
        not isinstance(value, str)
        or not SAFE_ID.fullmatch(value)
        or value in {".", ".."}
    ):
        raise LibraryError("invalid_input", f"{field} 必须是学校返回的 ID。")
    return value


def safe_date(value: str) -> str:
    if not isinstance(value, str) or not DATE_RE.fullmatch(value):
        raise LibraryError("invalid_input", "date 必须是显式 YYYY-MM-DD。")
    try:
        Date.fromisoformat(value)
    except ValueError:
        raise LibraryError("invalid_input", "date 不是有效日期。") from None
    return value


def identity_hash(user: LibraryUser) -> str:
    raw = f"libseat\0{user.id}\0{user.username}".encode()
    return hashlib.sha256(raw).hexdigest()


@dataclass(frozen=True)
class LibraryUser:
    id: str
    username: str
    name: str

    def public(self) -> dict:
        return {"identity_verified": bool(self.id and self.username)}


@dataclass(frozen=True)
class Building:
    id: str
    name: str


@dataclass(frozen=True)
class Floor:
    floor_num: int
    floor_name: str


@dataclass(frozen=True)
class Room:
    room_id: str
    name: str
    floor: int
    floor_name: str | None = None


@dataclass(frozen=True)
class Seat:
    id: str
    name: str | None
    row: int
    col: int
    type: str
    enabled: bool
    status: str
    local_only: bool

    @property
    def is_seat(self) -> bool:
        return self.type.lower() == "seat"

    @property
    def selectable(self) -> bool:
        return (
            self.is_seat
            and self.enabled
            and not self.local_only
            and self.status in {"FREE", "YESSELECT"}
        )

    def public(self) -> dict:
        return {
            "seat_id": self.id,
            "name": self.name,
            "row": self.row,
            "col": self.col,
            "type": self.type,
            "enabled": self.enabled,
            "status": self.status,
            "local_only": self.local_only,
            "selectable": self.selectable,
        }


@dataclass(frozen=True)
class Layout:
    rows: int
    cols: int
    seats: tuple[Seat, ...]


@dataclass(frozen=True)
class TimeOption:
    id: str
    value: str

    def public(self) -> dict:
        return {"id": self.id, "value": self.value}


@dataclass(frozen=True)
class Reservation:
    id: str
    date: str
    begin: str
    end: str
    location: str
    status: str
    seat_id: str | None = None
    room_id: str | None = None

    def public(self) -> dict:
        return {
            "reservation_id": self.id,
            "date": self.date,
            "begin": self.begin,
            "end": self.end,
            "location": self.location,
            "status": self.status,
            "seat_id": self.seat_id,
            "room_id": self.room_id,
        }


@dataclass(frozen=True)
class ReservationResult:
    items: tuple[Reservation, ...]
    empty_state: Literal["data_null", "array_empty"] | None


@dataclass(frozen=True)
class Settings:
    captcha_required: bool | None



def parse_object(body: str) -> dict:
    _closed_source()


def ensure_success(root: dict) -> None:
    _closed_source()


def parse_user(body: str) -> LibraryUser:
    _closed_source()


def parse_exchange_token(body: str) -> str:
    _closed_source()


def parse_filters(body: str) -> tuple[list[str], list[Building]]:
    _closed_source()


def parse_floors(body: str) -> list[Floor]:
    _closed_source()


def parse_rooms(body: str) -> list[Room]:
    _closed_source()


def parse_layout(body: str) -> Layout:
    _closed_source()


def parse_times(body: str, key: str) -> list[TimeOption]:
    _closed_source()


def parse_settings(body: str) -> Settings:
    _closed_source()


def parse_reservations(body: str) -> ReservationResult:
    _closed_source()

def minutes(value: str) -> int | None:
    parts = value.strip().split(":")
    if len(parts) < 2:
        return None
    try:
        hour, minute = int(parts[0]), int(parts[1])
    except ValueError:
        return None
    if not 0 <= hour <= 23 or not 0 <= minute <= 59:
        return None
    return hour * 60 + minute


def reservation_active(status: str) -> bool | None:
    """True/False only for observed statuses; unknown is not treated as either."""
    value = status.strip().upper()
    if value in ACTIVE_RESERVATION_STATUS:
        return True
    if value in TERMINAL_RESERVATION_STATUS:
        return False
    return None


def _bounded_token(text: str, token: str, *, seat: bool) -> re.Match[str] | None:
    if not text or not token:
        return None
    # A room may be followed by a seat separator ("3F-A01"). A seat may not be
    # followed by another seat-like suffix ("A01-1", "A01_1", "A01.1", "A010").
    after = (
        r"(?![0-9A-Za-z\u4e00-\u9fff._-])"
        if seat
        else r"(?![0-9A-Za-z\u4e00-\u9fff])"
    )
    pattern = (
        r"(?<![0-9A-Za-z\u4e00-\u9fff])"
        + re.escape(token.casefold())
        + after
    )
    return re.search(pattern, text.casefold())


def _location_has_room_and_seat(location: str, room_name: str, seat_name: str) -> bool:
    if room_name.casefold() == seat_name.casefold():
        return False
    room_match = _bounded_token(location, room_name, seat=False)
    seat_match = _bounded_token(location, seat_name, seat=True)
    if room_match is None or seat_match is None:
        return False
    return room_match.start() < seat_match.start()


def reservation_matches(
    reservation: Reservation,
    *,
    date: str,
    begin: str,
    end: str,
    seat_name: str | None,
    seat_id: str | None = None,
    room_id: str | None = None,
    room_name: str | None = None,
    room_name_unique: bool = False,
    seat_name_unique: bool = False,
) -> tuple[bool, str | None]:
    if reservation.date.strip() != date:
        return False, None
    expected_begin, expected_end = minutes(begin), minutes(end)
    actual_begin, actual_end = minutes(reservation.begin), minutes(reservation.end)
    if None in {expected_begin, expected_end, actual_begin, actual_end}:
        return False, None
    if actual_begin != expected_begin or actual_end != expected_end:
        return False, None

    reservation_seat = (reservation.seat_id or "").strip()
    reservation_room = (reservation.room_id or "").strip()
    target_seat = (seat_id or "").strip()
    target_room = (room_id or "").strip()
    room_name = room_name.strip() if room_name else None
    seat_name = seat_name.strip() if seat_name else None

    # Strongest evidence: both stable IDs returned by the reservation API.
    if reservation_seat and reservation_room:
        if not target_seat or not target_room:
            return False, None
        if reservation_seat != target_seat or reservation_room != target_room:
            return False, None
        return True, "seat_room_id"

    if reservation_seat:
        if not target_seat or reservation_seat != target_seat:
            return False, None
        if not room_name or not room_name_unique:
            return False, None
        if not seat_name or not seat_name_unique:
            return False, None
        if not _location_has_room_and_seat(reservation.location, room_name, seat_name):
            return False, None
        return True, "seat_id_location"

    if reservation_room:
        if not target_room or reservation_room != target_room:
            return False, None
        if not seat_name or not seat_name_unique:
            return False, None
        if not _bounded_token(reservation.location, seat_name, seat=True):
            return False, None
        return True, "room_id_location"

    # Text-only fallback requires a unique room name and a unique seat name.
    if not room_name or not seat_name:
        return False, None
    if not room_name_unique or not seat_name_unique:
        return False, None
    if not _location_has_room_and_seat(reservation.location, room_name, seat_name):
        return False, None
    return True, "location"


def overlaps(
    reservation: Reservation, *, date: str, begin: str, end: str
) -> bool | None:
    if reservation.date.strip() != date:
        return False
    if reservation_active(reservation.status) is False:
        return False
    left, right = minutes(begin), minutes(end)
    other_left, other_right = minutes(reservation.begin), minutes(reservation.end)
    if None in {left, right, other_left, other_right}:
        return None
    return left < other_right and other_left < right



class LibrarySeatClient:
    """Fail-closed placeholder for closed-sourced library seat queries."""

    def __init__(
        self,
        transport: httpx.AsyncBaseTransport | None = None,
        *,
        timeout: httpx.Timeout | None = None,
        max_bytes: int = MAX_RESPONSE_BYTES,
        concurrency: int = MAX_CONCURRENCY,
    ):
        self.transport = transport
        self.timeout = timeout or DEFAULT_TIMEOUT
        self.max_bytes = max_bytes
        self.concurrency = max(1, concurrency)

    async def exchange_app_token(self, app_token: str) -> str:
        _closed_source()

    async def user(self, token: str) -> LibraryUser:
        _closed_source()

    async def filters(self, token: str) -> tuple[list[str], list[Building]]:
        _closed_source()

    async def floors(self, token: str, building_id: str) -> list[Floor]:
        _closed_source()

    async def rooms(self, token: str, building_id: str, day: str) -> list[Room]:
        _closed_source()

    async def layout(self, token: str, room_id: str, day: str) -> Layout:
        _closed_source()

    async def start_times(self, token: str, seat_id: str, day: str) -> list[TimeOption]:
        _closed_source()

    async def end_times(
        self, token: str, seat_id: str, day: str, start_id: str
    ) -> list[TimeOption]:
        _closed_source()

    async def reservations(self, token: str) -> ReservationResult:
        _closed_source()

    async def settings(self, token: str) -> Settings:
        _closed_source()

    async def free_book(
        self,
        token: str,
        *,
        user: LibraryUser,
        day: str,
        seat_id: str,
        start_id: str,
        end_id: str,
    ) -> None:
        _closed_source()
