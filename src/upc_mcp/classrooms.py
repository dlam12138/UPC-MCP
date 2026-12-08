"""Fail-closed free classroom adapter with preserved local query validation."""

from __future__ import annotations

import asyncio
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from dataclasses import field as dataclass_field
from datetime import date as Date
from datetime import datetime, timedelta, timezone
from typing import Any, Literal, NoReturn

import httpx

from .errors import CLOSED_SOURCE_CODE, CLOSED_SOURCE_MESSAGE

MAX_RESPONSE_BYTES = 2 * 1024 * 1024
MAX_CONCURRENCY = 4
DETAIL_CONCURRENCY = 4
DETAIL_DEADLINE_SECONDS = 30.0
MAX_DETAIL_REQUESTS = 300
DETAIL_STOP_CODES = frozenset(
    {
        "rate_limited",
        "access_denied",
        "network_error",
        "tls_error",
        "timeout",
        "redirect",
    }
)
RESERVED_NAME_MARKERS = ("研究生专用", "教师专用", "专用教室")


def is_reserved_name(name: str) -> bool:
    return any(marker in name for marker in RESERVED_NAME_MARKERS)
CONNECT_TIMEOUT_SECONDS = 10.0
READ_TIMEOUT_SECONDS = 15.0
DEFAULT_ROOM_LIMIT = 200
MAX_ROOM_LIMIT = 500
MAX_ROOM_OFFSET = 100_000
REQUEST_TIMEOUT = httpx.Timeout(
    connect=CONNECT_TIMEOUT_SECONDS,
    read=READ_TIMEOUT_SECONDS,
    write=10.0,
    pool=10.0,
)
REQUEST_HEADERS = {
    "Accept": "application/json",
    "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
}
CHINA_TIMEZONE = timezone(timedelta(hours=8), "Asia/Shanghai")

CAMPUSES = ("唐岛湾校区", "古镇口校区")
CAMPUS_ALIASES = {
    "唐岛湾校区": "唐岛湾校区",
    "唐岛湾": "唐岛湾校区",
    "古镇口校区": "古镇口校区",
    "古镇口": "古镇口校区",
}
PERIOD_GROUPS = {
    "上午": (1, 2, 3, 4, 5),
    "下午": (6, 7, 8, 9),
    "晚上": (10, 11, 12),
}
DATE_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}\Z")
INTEGER_RE = re.compile(r"-?[0-9]+\Z")
MIN_DATE = Date(2000, 1, 1)
MAX_DATE = Date(2100, 12, 31)


class ClassroomError(Exception):
    """Fixed, credential-free error crossing the adapter/service boundary."""

    def __init__(self, code: str, message: str, *, details: dict[str, Any] | None = None):
        self.code = code
        self.details = details or {}
        super().__init__(message)

    def payload(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "status": self.code,
            "source_system": "classrooms",
            "error": {"message": str(self)},
        }
        payload.update(self.details)
        return payload


def now() -> str:
    """Return a China-time timestamp without depending on a system tz database."""
    return datetime.now(CHINA_TIMEZONE).isoformat(timespec="seconds")


def _invalid(message: str) -> ClassroomError:
    return ClassroomError("schema_changed", message)


def _normalize_campus(value: object) -> str:
    if not isinstance(value, str):
        raise ClassroomError(
            "invalid_campus",
            "校区必须是唐岛湾校区或古镇口校区。",
            details={"allowed_campuses": list(CAMPUSES)},
        )
    campus = CAMPUS_ALIASES.get(value.strip())
    if campus is None:
        raise ClassroomError(
            "invalid_campus",
            "校区必须是唐岛湾校区或古镇口校区。",
            details={"allowed_campuses": list(CAMPUSES)},
        )
    return campus


def _normalize_date(value: object) -> Date:
    if not isinstance(value, str):
        raise ClassroomError("invalid_date", "日期必须显式提供为 YYYY-MM-DD。")
    raw = value.strip()
    if DATE_RE.fullmatch(raw) is None:
        raise ClassroomError("invalid_date", "日期必须显式提供为 YYYY-MM-DD。")
    try:
        parsed = Date.fromisoformat(raw)
    except ValueError:
        raise ClassroomError("invalid_date", "日期不是有效的公历日期。") from None
    if not MIN_DATE <= parsed <= MAX_DATE:
        raise ClassroomError(
            "invalid_date",
            f"日期必须位于 {MIN_DATE.isoformat()} 至 {MAX_DATE.isoformat()} 之间。",
        )
    return parsed


def _normalize_periods(value: object) -> tuple[int, ...]:
    if isinstance(value, (str, bytes)) or not isinstance(
        value, (list, tuple, set, frozenset)
    ):
        raise ClassroomError(
            "invalid_periods",
            "节次必须是 1–12 的整数数组，且至少选择一节；第 13 节尚未验证。",
        )
    periods: set[int] = set()
    for item in value:
        if isinstance(item, bool) or not isinstance(item, int):
            raise ClassroomError(
                "invalid_periods",
                "节次必须是 1–12 的整数，且至少选择一节；第 13 节尚未验证。",
            )
        if item == 13:
            raise ClassroomError(
                "unsupported_period",
                "第 13 节尚未验证或受校内接口闭源限制；"
                "本工具不把它当作可用，也不猜成 1–12。",
                details={
                    "period": 13,
                    "supported_periods": [1, 12],
                    "reason": "detail_c13_empty",
                },
            )
        if not 1 <= item <= 12:
            raise ClassroomError(
                "invalid_periods",
                "节次必须是 1–12 的整数，且至少选择一节；第 13 节尚未验证。",
            )
        periods.add(item)
    if not periods:
        raise ClassroomError(
            "invalid_periods",
            "节次必须是 1–12 的整数，且至少选择一节；第 13 节尚未验证。",
        )
    return tuple(sorted(periods))


def _normalize_building(value: object) -> str:
    if not isinstance(value, str):
        raise ClassroomError("invalid_building", "教学楼必须是“全部”或学校返回的楼标识。")
    building = value.strip()
    if (
        not building
        or len(building) > 100
        or any(ord(character) < 32 or ord(character) == 127 for character in building)
    ):
        raise ClassroomError("invalid_building", "教学楼必须是“全部”或学校返回的楼标识。")
    return building


def selected_period_groups(periods: Iterable[int]) -> list[str]:
    selected = set(periods)
    return [
        label
        for label, group_periods in PERIOD_GROUPS.items()
        if any(period in selected for period in group_periods)
    ]


@dataclass(frozen=True)
class ClassroomQuery:
    campus: str
    date: Date
    building: str
    periods: tuple[int, ...]

    @classmethod
    def create(
        cls,
        *,
        campus: object,
        date: object,
        periods: object,
        building: object = "全部",
    ) -> ClassroomQuery:
        return cls(
            campus=_normalize_campus(campus),
            date=_normalize_date(date),
            building=_normalize_building(building),
            periods=_normalize_periods(periods),
        )

    def public(self) -> dict[str, Any]:
        return {
            "campus": self.campus,
            "date": self.date.isoformat(),
            "building": self.building,
            "periods": list(self.periods),
            "selected_period_groups": selected_period_groups(self.periods),
        }


@dataclass(frozen=True)
class BuildingOption:
    id: str
    name: str

    def public(self) -> dict[str, str]:
        return {"id": self.id, "name": self.name}


@dataclass(frozen=True)
class ClassroomRoom:
    code: str
    name: str
    building: str
    campus: str
    capacity: int | None
    occupancy: Literal["available", "occupied", "unknown"] = "unknown"
    occupancy_source: Literal["detail", "unknown", "unverified"] = "unverified"

    @property
    def access_restriction(self) -> tuple[str, ...]:
        """Name-only access hints; never proof of admission or exclusion."""

        return tuple(marker for marker in RESERVED_NAME_MARKERS if marker in self.name)

    @property
    def reserved(self) -> bool:
        """Deprecated compatibility alias for a name-only access hint."""

        return bool(self.access_restriction)

    @property
    def occupancy_unknown(self) -> bool:
        return self.occupancy == "unknown"

    @property
    def occupied(self) -> bool | None:
        """Compatibility projection of :attr:`occupancy`."""

        if self.occupancy == "unknown":
            return None
        return self.occupancy == "occupied"

    @property
    def ordinary_self_study(self) -> bool:
        return self.occupancy == "available" and not self.access_restriction

    @property
    def availability(self) -> str:
        if self.occupancy != "available":
            return self.occupancy
        return "available_restricted" if self.access_restriction else "available"

    def public(self) -> dict[str, Any]:
        markers = self.access_restriction
        return {
            "code": self.code,
            "name": self.name,
            "building": self.building,
            "campus": self.campus,
            "capacity": self.capacity,
            "occupied": None if self.occupancy == "unknown" else self.occupancy == "occupied",
            "occupancy": self.occupancy,
            "availability": self.availability,
            "occupancy_source": self.occupancy_source,
            "occupancy_unknown": self.occupancy_unknown,
            "access_restriction": (
                {
                    "kind": "name_marker",
                    "markers": list(markers),
                    "basis": "room_name",
                    "proves_access": False,
                }
                if markers
                else None
            ),
            "reserved": bool(markers),
            "ordinary_self_study": self.ordinary_self_study,
            "search_all_conflict": False,
        }


@dataclass(frozen=True)
class RoomDetail:
    """One room's per-period occupancy from the official detail endpoint."""

    code: str
    date: Date
    occupied_periods: frozenset[int]


@dataclass(frozen=True)
class DetailLookup:
    """A detail lookup result; ``None`` periods mean the room is unverified."""

    code: str
    occupied_periods: frozenset[int] | None
    error: str | None = None
    http_status: int | None = None

    @property
    def verified(self) -> bool:
        return self.occupied_periods is not None


@dataclass(frozen=True)
class ClassroomVerification:
    """Coverage of per-room detail records.

    ``search_all_occupied`` is retained only as an ignored diagnostic count of
    diagnostic payload; it does not participate in any decision.
    ``availability_certainty`` therefore depends only on detail coverage and
    detail evidence, not on access-restriction name hints.
    """

    search_all_occupied: int = 0
    detail_checked: int = 0
    detail_occupied: int = 0
    detail_failed: int = 0
    unknown: int = 0
    restricted: int = 0
    unqueried: int = 0
    timed_out: int = 0
    checked_all_rooms: bool = True

    @property
    def request_complete(self) -> bool:
        """Whether every planned detail request completed without failure."""

        return self.detail_failed == 0 and self.unqueried == 0

    @property
    def conflicts(self) -> int:
        """Deprecated compatibility constant; legacy conflict check."""

        return 0

    @property
    def reserved(self) -> int:
        """Deprecated compatibility alias for ``restricted``."""

        return self.restricted

    @property
    def complete(self) -> bool:
        """Deprecated alias for :attr:`request_complete`."""

        return self.request_complete

    @property
    def availability_certainty(self) -> str:
        if not self.request_complete:
            return "partial"
        if not self.checked_all_rooms:
            return "partial"
        if self.unknown:
            return "partial"
        return "records_verified"

    def public(self) -> dict[str, Any]:
        return {
            "search_all_occupied": self.search_all_occupied,
            "search_all_occupied_used": False,
            "detail_checked": self.detail_checked,
            "detail_occupied": self.detail_occupied,
            "detail_failed": self.detail_failed,
            "unknown": self.unknown,
            "conflicts": 0,
            "reserved": self.restricted,
            "restricted": self.restricted,
            "unqueried": self.unqueried,
            "timed_out": self.timed_out,
            "checked_all_rooms": self.checked_all_rooms,
            "request_complete": self.request_complete,
            "availability_certainty": self.availability_certainty,
            "complete": self.complete,
        }


@dataclass(frozen=True)
class ClassroomDirectory:
    rooms: tuple[ClassroomRoom, ...]
    building_options: tuple[BuildingOption, ...]
    search_all_diagnostic: dict[str, Any] = dataclass_field(default_factory=dict)

    def public_buildings(self) -> list[str]:
        return [option.id for option in self.building_options]

    def public_building_options(self) -> list[dict[str, str]]:
        return [option.public() for option in self.building_options]



def _closed_source() -> NoReturn:
    raise ClassroomError(CLOSED_SOURCE_CODE, CLOSED_SOURCE_MESSAGE)


def build_form(query: ClassroomQuery) -> str:
    _closed_source()


def build_detail_form(code: str, day: Date) -> str:
    _closed_source()


def parse_response(body: bytes | str, query: ClassroomQuery) -> ClassroomDirectory:
    _closed_source()


def parse_detail(body: bytes | str, query: ClassroomQuery, code: str) -> RoomDetail:
    _closed_source()


class FreeClassroomClient:
    """Fail-closed placeholder for closed-sourced classroom queries."""

    def __init__(
        self,
        transport: httpx.AsyncBaseTransport | None = None,
        timeout: httpx.Timeout | None = None,
    ):
        self.transport = transport
        self.timeout = timeout or REQUEST_TIMEOUT

    async def fetch(
        self,
        query: ClassroomQuery,
        *,
        gate: asyncio.Semaphore | None = None,
    ) -> ClassroomDirectory:
        _closed_source()

    async def fetch_details(
        self,
        query: ClassroomQuery,
        codes: Sequence[str],
        *,
        concurrency: int = DETAIL_CONCURRENCY,
        deadline: float = DETAIL_DEADLINE_SECONDS,
        gate: asyncio.Semaphore | None = None,
    ) -> dict[str, DetailLookup]:
        _closed_source()
