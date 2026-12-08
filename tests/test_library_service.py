from __future__ import annotations

import asyncio
import json

import pytest
from pydantic import SecretStr

from upc_mcp.errors import CLOSED_SOURCE_CODE
from upc_mcp.library_seat import (
    Building,
    Floor,
    Layout,
    LibraryError,
    LibraryUser,
    Reservation,
    ReservationResult,
    Room,
    Seat,
    Settings,
    TimeOption,
    identity_hash,
)
from upc_mcp.library_service import LibraryService
from upc_mcp.library_session import LibraryBookingLock, LibrarySession, LibraryStore

TOKEN = "synthetic-seat-token-secret"
DATE = "2026-11-01"
USER = LibraryUser(id="user-1", username="20200001", name="合成测试")


class FakeLibraryClient:
    def __init__(self) -> None:
        self.user_model = USER
        self.user_exception: Exception | None = None
        self.user_calls: list[str] = []
        self.filters_exception: Exception | None = None
        self.filters_dates = [DATE, "2026-11-02"]
        self.filters_buildings = [Building("b1", "图书馆"), Building("b2", "东馆")]
        self.room_names = {
            "r1": "3F",
            "r2": "4F",
            "r3": "5F",
            "r4": "东1F",
            "r5": "东2F",
        }
        self.seat_name = "A01"
        self.seat_enabled = True
        self.seat_status = "FREE"
        self.seat_local = False
        self.reservations_items: list[Reservation] = []
        self.reservations_empty_state: str | None = "data_null"
        self.reservations_error: Exception | None = None
        self.captcha: bool | None = False
        self.book_calls = 0
        self.book_error: Exception | None = None
        self.book_append = True
        self.book_location = "3F-A01"
        self.book_status = "RESERVE"
        self.book_room_id: str | None = None
        self.book_seat_id: str | None = None
        self.book_entered: asyncio.Event | None = None
        self.book_block: asyncio.Event | None = None
        self.user_entered: asyncio.Event | None = None
        self.user_block: asyncio.Event | None = None
        self.filters_entered: asyncio.Event | None = None
        self.filters_block: asyncio.Event | None = None
        self.exchange_calls: list[str] = []

    async def exchange_app_token(self, app_token: str) -> str:
        self.exchange_calls.append(app_token)
        return "exchanged-seat-token"

    async def user(self, token: str) -> LibraryUser:
        self.user_calls.append(token)
        if self.user_entered is not None:
            self.user_entered.set()
        if self.user_block is not None:
            await self.user_block.wait()
        if self.user_exception is not None:
            raise self.user_exception
        return self.user_model

    async def filters(self, token: str) -> tuple[list[str], list[Building]]:
        if self.filters_entered is not None:
            self.filters_entered.set()
        if self.filters_block is not None:
            await self.filters_block.wait()
        if self.filters_exception is not None:
            raise self.filters_exception
        return list(self.filters_dates), list(self.filters_buildings)

    async def floors(self, token: str, building_id: str) -> list[Floor]:
        return [Floor(floor_num=3, floor_name="三层")]

    async def rooms(self, token: str, building_id: str, day: str) -> list[Room]:
        ids = ["r4", "r5"] if building_id == "b2" else ["r1", "r2", "r3"]
        return [Room(room_id=rid, name=self.room_names[rid], floor=3) for rid in ids]

    async def layout(self, token: str, room_id: str, day: str) -> Layout:
        return Layout(
            rows=2,
            cols=2,
            seats=(
                Seat(
                    id="s1",
                    name=self.seat_name or None,
                    row=1,
                    col=1,
                    type="seat",
                    enabled=self.seat_enabled,
                    status=self.seat_status,
                    local_only=self.seat_local,
                ),
                Seat(
                    id="s2",
                    name="A02",
                    row=1,
                    col=2,
                    type="seat",
                    enabled=True,
                    status="FREE",
                    local_only=False,
                ),
                Seat(
                    id="s3",
                    name="B01",
                    row=2,
                    col=1,
                    type="seat",
                    enabled=True,
                    status="BOOKED",
                    local_only=False,
                ),
            ),
        )

    async def start_times(self, token: str, seat_id: str, day: str) -> list[TimeOption]:
        return [
            TimeOption("t1", "08:00"),
            TimeOption("t2", "09:00"),
            TimeOption("now", "08:00"),
        ]

    async def end_times(
        self, token: str, seat_id: str, day: str, start_id: str
    ) -> list[TimeOption]:
        return [TimeOption("e1", "10:00"), TimeOption("e2", "11:00")]

    async def reservations(self, token: str) -> ReservationResult:
        if self.reservations_error is not None:
            raise self.reservations_error
        if not self.reservations_items:
            empty = self.reservations_empty_state or "data_null"
            return ReservationResult(items=(), empty_state=empty)
        return ReservationResult(items=tuple(self.reservations_items), empty_state=None)

    async def settings(self, token: str) -> Settings:
        return Settings(captcha_required=self.captcha)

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
        self.book_calls += 1
        if self.book_entered is not None:
            self.book_entered.set()
        if self.book_block is not None:
            await self.book_block.wait()
        if self.book_error is not None:
            raise self.book_error
        if self.book_append:
            self.reservations_items.append(
                Reservation(
                    id="res-new",
                    date=day,
                    begin="08:00",
                    end="10:00",
                    location=self.book_location,
                    status=self.book_status,
                    room_id=self.book_room_id,
                    seat_id=self.book_seat_id,
                )
            )


def make_store(tmp_path) -> LibraryStore:
    tmp_path.mkdir(parents=True, exist_ok=True)
    return LibraryStore(tmp_path)


def put_session(store: LibraryStore, token: str = TOKEN) -> LibrarySession:
    digest = identity_hash(USER)
    session = LibrarySession(
        token=SecretStr(token),
        user_id=USER.id,
        username=USER.username,
        name=USER.name,
        identity_hash=digest,
        identity_stable=True,
        binding_id=digest,
        state="stored",
        source="browser_seat_token",
    )
    store.replace(session)
    return session


def service_for(tmp_path, api: FakeLibraryClient | None = None) -> LibraryService:
    store = make_store(tmp_path)
    put_session(store)
    return LibraryService(store, client=api or FakeLibraryClient())


def test_real_library_service_fails_closed(tmp_path):
    store = make_store(tmp_path)
    put_session(store)
    service = LibraryService(store)

    async def scenario():
        with pytest.raises(LibraryError) as error:
            await service.filters()
        assert error.value.code == CLOSED_SOURCE_CODE

    asyncio.run(scenario())


def test_query_surface_uses_real_ids_and_pagination(tmp_path):
    api = FakeLibraryClient()
    service = service_for(tmp_path, api)

    async def scenario():
        filters = await service.filters()
        assert filters["buildings"] == [
            {"building_id": "b1", "name": "图书馆"},
            {"building_id": "b2", "name": "东馆"},
        ]

        rooms = await service.rooms("b1", DATE, offset=1, limit=2)
        assert [item["room_id"] for item in rooms["rooms"]] == ["r2", "r3"]
        assert rooms["total"] == 3
        assert rooms["returned"] == 2

        seats = await service.seats("r1", DATE)
        assert seats["layout_total"] == 3
        assert seats["total"] == 3
        assert seats["available_total"] == 2

        options = await service.times("s1", DATE)
        assert [item["id"] for item in options["starts"]] == ["t1", "t2", "now"]
        ends = await service.times("s1", DATE, start_id="t1")
        assert ends["start"]["value"] == "08:00"
        assert [item["id"] for item in ends["ends"]] == ["e1", "e2"]

        reservations = await service.reservations()
        assert reservations["status"] == "empty"
        assert reservations["empty_state"] == "data_null"

    asyncio.run(scenario())


def test_missing_current_reservation_data_is_schema_error(tmp_path):
    api = FakeLibraryClient()
    api.reservations_error = LibraryError("schema_changed", "bad schema")
    service = service_for(tmp_path, api)

    async def scenario():
        with pytest.raises(LibraryError) as error:
            await service.reservations()
        assert error.value.code == "schema_changed"

    asyncio.run(scenario())


def test_auth_expiry_marks_session_and_does_not_retry(tmp_path):
    api = FakeLibraryClient()
    api.reservations_error = LibraryError("auth_expired", "expired")
    service = service_for(tmp_path, api)

    async def scenario():
        with pytest.raises(LibraryError) as first:
            await service.reservations()
        assert first.value.code == "auth_expired"
        with pytest.raises(LibraryError) as second:
            await service.reservations()
        assert second.value.code == "auth_required"

    asyncio.run(scenario())
    assert service.store.load().state == "auth_expired"


def test_book_success_is_confirmed_by_new_reservation(tmp_path):
    api = FakeLibraryClient()
    service = service_for(tmp_path, api)

    async def scenario():
        result = await service.book(
            room_id="r1",
            seat_id="s1",
            day=DATE,
            start_id="t1",
            end_id="e1",
        )
        assert result["status"] == "booked"
        assert result["submitted"] is True
        assert result["verified"] is True
        assert result["reservation"]["reservation_id"] == "res-new"
        assert api.book_calls == 1
        receipts = json.loads(service.receipts_path.read_text(encoding="utf-8"))
        assert list(receipts["records"].values())[0]["status"] == "success"

    asyncio.run(scenario())


def test_identical_existing_reservation_is_not_resubmitted(tmp_path):
    api = FakeLibraryClient()
    api.reservations_items = [
        Reservation(
            id="res-existing",
            date=DATE,
            begin="08:00",
            end="10:00",
            location="3F-A01",
            status="RESERVE",
        )
    ]
    service = service_for(tmp_path, api)

    async def scenario():
        result = await service.book(
            room_id="r1",
            seat_id="s1",
            day=DATE,
            start_id="t1",
            end_id="e1",
        )
        assert result["status"] == "already_booked"
        assert result["submitted"] is False
        assert api.book_calls == 0

    asyncio.run(scenario())


def test_overlapping_existing_reservation_blocks_write(tmp_path):
    api = FakeLibraryClient()
    api.reservations_items = [
        Reservation(
            id="res-existing",
            date=DATE,
            begin="09:00",
            end="11:00",
            location="A02",
            status="RESERVE",
        )
    ]
    service = service_for(tmp_path, api)

    async def scenario():
        with pytest.raises(LibraryError) as error:
            await service.book(
                room_id="r1",
                seat_id="s1",
                day=DATE,
                start_id="t1",
                end_id="e1",
            )
        assert error.value.code == "reservation_conflict"
        assert api.book_calls == 0

    asyncio.run(scenario())


def test_captcha_blocks_before_any_post(tmp_path):
    api = FakeLibraryClient()
    api.captcha = True
    service = service_for(tmp_path, api)

    async def scenario():
        with pytest.raises(LibraryError) as error:
            await service.book(
                room_id="r1",
                seat_id="s1",
                day=DATE,
                start_id="t1",
                end_id="e1",
            )
        assert error.value.code == "requires_user_action"
        assert error.value.details["action"] == "complete_captcha_in_official_page"
        assert api.book_calls == 0

    asyncio.run(scenario())


def test_seat_without_stable_name_blocks_before_any_post(tmp_path):
    api = FakeLibraryClient()
    api.seat_name = ""
    service = service_for(tmp_path, api)

    async def scenario():
        with pytest.raises(LibraryError) as error:
            await service.book(
                room_id="r1",
                seat_id="s1",
                day=DATE,
                start_id="t1",
                end_id="e1",
            )
        assert error.value.code == "seat_not_available"
        assert error.value.details["reason"] == "seat_name_unavailable"
        assert api.book_calls == 0

    asyncio.run(scenario())


def test_now_start_is_rejected_before_any_post(tmp_path):
    api = FakeLibraryClient()
    service = service_for(tmp_path, api)

    async def scenario():
        with pytest.raises(LibraryError) as error:
            await service.book(
                room_id="r1",
                seat_id="s1",
                day=DATE,
                start_id="now",
                end_id="e1",
            )
        assert error.value.code == "unsupported"
        assert error.value.details["action"] == "choose_explicit_start"
        assert api.book_calls == 0

    asyncio.run(scenario())


def test_same_room_name_in_two_rooms_keeps_pending(tmp_path):
    api = FakeLibraryClient()
    api.room_names["r2"] = "3F"
    service = service_for(tmp_path, api)

    async def scenario():
        result = await service.book(
            room_id="r1",
            seat_id="s1",
            day=DATE,
            start_id="t1",
            end_id="e1",
        )
        assert result["status"] == "pending_confirmation"
        assert result["reason"] == "verification_mismatch"
        assert api.book_calls == 1

    asyncio.run(scenario())


def test_terminal_identical_reservation_is_not_already_booked(tmp_path):
    api = FakeLibraryClient()
    api.reservations_items = [
        Reservation(
            id="res-cancelled",
            date=DATE,
            begin="08:00",
            end="10:00",
            location="3F-A01",
            status="CANCEL",
        )
    ]
    service = service_for(tmp_path, api)

    async def scenario():
        result = await service.book(
            room_id="r1",
            seat_id="s1",
            day=DATE,
            start_id="t1",
            end_id="e1",
        )
        assert result["status"] == "booked"
        assert result["submitted"] is True
        assert api.book_calls == 1

    asyncio.run(scenario())


def test_new_terminal_record_does_not_count_as_booked(tmp_path):
    api = FakeLibraryClient()
    api.book_status = "CANCEL"
    service = service_for(tmp_path, api)

    async def scenario():
        result = await service.book(
            room_id="r1",
            seat_id="s1",
            day=DATE,
            start_id="t1",
            end_id="e1",
        )
        assert result["status"] == "pending_confirmation"
        assert result["reason"] == "verification_inactive"
        assert result["submitted"] is None

    asyncio.run(scenario())


def test_exact_room_and_seat_ids_confirm_ambiguous_location(tmp_path):
    api = FakeLibraryClient()
    api.book_location = "A010"
    api.book_room_id = "r1"
    api.book_seat_id = "s1"
    service = service_for(tmp_path, api)

    async def scenario():
        result = await service.book(
            room_id="r1",
            seat_id="s1",
            day=DATE,
            start_id="t1",
            end_id="e1",
        )
        assert result["status"] == "booked"
        assert result["reservation"]["room_id"] == "r1"
        assert result["reservation"]["seat_id"] == "s1"

    asyncio.run(scenario())


def test_existing_reservation_with_exact_ids_is_already_booked(tmp_path):
    api = FakeLibraryClient()
    api.reservations_items = [
        Reservation(
            id="res-existing",
            date=DATE,
            begin="08:00",
            end="10:00",
            location="A010",
            status="RESERVE",
            room_id="r1",
            seat_id="s1",
        )
    ]
    service = service_for(tmp_path, api)

    async def scenario():
        result = await service.book(
            room_id="r1",
            seat_id="s1",
            day=DATE,
            start_id="t1",
            end_id="e1",
        )
        assert result["status"] == "already_booked"
        assert result["submitted"] is False
        assert api.book_calls == 0

    asyncio.run(scenario())


def test_same_date_time_other_room_reservation_blocks(tmp_path):
    api = FakeLibraryClient()
    api.reservations_items = [
        Reservation(
            id="res-other-room",
            date=DATE,
            begin="08:00",
            end="10:00",
            location="4F-A02",
            status="RESERVE",
        )
    ]
    service = service_for(tmp_path, api)

    async def scenario():
        with pytest.raises(LibraryError) as error:
            await service.book(
                room_id="r1",
                seat_id="s1",
                day=DATE,
                start_id="t1",
                end_id="e1",
            )
        assert error.value.code == "reservation_conflict"
        assert api.book_calls == 0

    asyncio.run(scenario())


def test_a01_a010_and_adjacent_suffix_are_not_already_booked(tmp_path):
    for location in ("3F-A010", "3F-A01-1"):
        api = FakeLibraryClient()
        api.reservations_items = [
            Reservation(
                id="res-other",
                date=DATE,
                begin="08:00",
                end="10:00",
                location=location,
                status="RESERVE",
            )
        ]
        service = service_for(tmp_path / location.replace("-", "_"), api)

        async def scenario(service=service, api=api):
            with pytest.raises(LibraryError) as error:
                await service.book(
                    room_id="r1",
                    seat_id="s1",
                    day=DATE,
                    start_id="t1",
                    end_id="e1",
                )
            assert error.value.code == "reservation_conflict"
            assert api.book_calls == 0

        asyncio.run(scenario())


def test_unselectable_seat_blocks_before_any_post(tmp_path):
    api = FakeLibraryClient()
    api.seat_local = True
    service = service_for(tmp_path, api)

    async def scenario():
        with pytest.raises(LibraryError) as error:
            await service.book(
                room_id="r1",
                seat_id="s1",
                day=DATE,
                start_id="t1",
                end_id="e1",
            )
        assert error.value.code == "seat_not_available"
        assert api.book_calls == 0

    asyncio.run(scenario())


def test_http_500_is_pending_and_second_call_does_not_resend(tmp_path):
    api = FakeLibraryClient()
    api.book_error = LibraryError(
        "upstream_error", "http 500", details={"http_status": 500}
    )
    service = service_for(tmp_path, api)

    async def scenario():
        first = await service.book(
            room_id="r1",
            seat_id="s1",
            day=DATE,
            start_id="t1",
            end_id="e1",
        )
        assert first["status"] == "pending_confirmation"
        assert first["submitted"] is None
        assert first["retry"] is False
        assert first["response_success"] is False
        assert api.book_calls == 1
        second = await service.book(
            room_id="r1",
            seat_id="s1",
            day=DATE,
            start_id="t1",
            end_id="e1",
        )
        assert second["status"] == "pending_confirmation"
        assert second["reason"] == "previous_unknown"
        assert api.book_calls == 1

    asyncio.run(scenario())
    receipts = json.loads(service.receipts_path.read_text(encoding="utf-8"))
    assert list(receipts["records"].values())[0]["status"] == "unknown"


def test_timeout_is_pending_and_not_retried(tmp_path):
    api = FakeLibraryClient()
    api.book_error = LibraryError(
        "upstream_error", "timeout", details={"timeout": True}
    )
    service = service_for(tmp_path, api)

    async def scenario():
        result = await service.book(
            room_id="r1",
            seat_id="s1",
            day=DATE,
            start_id="t1",
            end_id="e1",
        )
        assert result["status"] == "pending_confirmation"
        assert result["reason"] == "timeout"
        assert result["retry"] is False
        assert api.book_calls == 1

    asyncio.run(scenario())


def test_success_response_without_matching_reservation_is_pending(tmp_path):
    api = FakeLibraryClient()
    api.book_append = False
    service = service_for(tmp_path, api)

    async def scenario():
        result = await service.book(
            room_id="r1",
            seat_id="s1",
            day=DATE,
            start_id="t1",
            end_id="e1",
        )
        assert result["status"] == "pending_confirmation"
        assert result["reason"] == "verification_mismatch"
        assert result["response_success"] is True
        assert result["submitted"] is None

    asyncio.run(scenario())


def test_non_json_and_unknown_business_code_are_pending(tmp_path):
    api = FakeLibraryClient()
    api.book_error = LibraryError("schema_changed", "not json")
    service = service_for(tmp_path, api)

    async def scenario():
        result = await service.book(
            room_id="r1",
            seat_id="s1",
            day=DATE,
            start_id="t1",
            end_id="e1",
        )
        assert result["status"] == "pending_confirmation"
        assert result["reason"] == "invalid_response"

    asyncio.run(scenario())

    api2 = FakeLibraryClient()
    api2.book_error = LibraryError("upstream_unknown", "unknown code 99")
    service2 = service_for(tmp_path / "second", api2)

    async def scenario2():
        result = await service2.book(
            room_id="r1",
            seat_id="s1",
            day=DATE,
            start_id="t1",
            end_id="e1",
        )
        assert result["status"] == "pending_confirmation"
        assert result["reason"] == "unknown_business_code"

    asyncio.run(scenario2())


def test_business_rejection_clears_receipt(tmp_path):
    api = FakeLibraryClient()
    api.book_error = LibraryError("business_rejected", "rejected")
    service = service_for(tmp_path, api)

    async def scenario():
        with pytest.raises(LibraryError) as error:
            await service.book(
                room_id="r1",
                seat_id="s1",
                day=DATE,
                start_id="t1",
                end_id="e1",
            )
        assert error.value.code == "business_rejected"
        assert api.book_calls == 1

    asyncio.run(scenario())
    receipts = json.loads(service.receipts_path.read_text(encoding="utf-8"))
    assert receipts["records"] == {}


def test_corrupt_receipt_refuses_write_but_queries_still_work(tmp_path):
    api = FakeLibraryClient()
    service = service_for(tmp_path, api)
    service.receipts_path.write_bytes(b"not-json")
    original = service.receipts_path.read_bytes()

    async def scenario():
        with pytest.raises(LibraryError) as error:
            await service.book(
                room_id="r1",
                seat_id="s1",
                day=DATE,
                start_id="t1",
                end_id="e1",
            )
        assert error.value.code == "local_error"
        assert error.value.details["submitted"] is None
        assert api.book_calls == 0
        reservations = await service.reservations()
        assert reservations["status"] == "empty"

    asyncio.run(scenario())
    assert service.receipts_path.read_bytes() == original


def test_receipt_is_written_before_the_post(tmp_path):
    api = FakeLibraryClient()
    service = service_for(tmp_path, api)

    async def scenario():
        api.book_entered = asyncio.Event()
        api.book_block = asyncio.Event()
        task = asyncio.create_task(
            service.book(
                room_id="r1",
                seat_id="s1",
                day=DATE,
                start_id="t1",
                end_id="e1",
            )
        )
        await asyncio.wait_for(api.book_entered.wait(), 2)
        receipts = json.loads(service.receipts_path.read_text(encoding="utf-8"))
        assert list(receipts["records"].values())[0]["status"] == "in_flight"
        api.book_block.set()
        result = await task
        assert result["status"] == "booked"

    asyncio.run(scenario())


def test_cancelled_booking_keeps_lock_until_post_finishes(tmp_path):
    api = FakeLibraryClient()
    service = service_for(tmp_path, api)

    async def scenario():
        api.book_entered = asyncio.Event()
        api.book_block = asyncio.Event()
        first = asyncio.create_task(
            service.book(
                room_id="r1",
                seat_id="s1",
                day=DATE,
                start_id="t1",
                end_id="e1",
            )
        )
        await asyncio.wait_for(api.book_entered.wait(), 2)
        second = asyncio.create_task(
            service.book(
                room_id="r1",
                seat_id="s1",
                day=DATE,
                start_id="t1",
                end_id="e1",
            )
        )
        await asyncio.sleep(0.1)
        assert not second.done()
        first.cancel()
        await asyncio.sleep(0.1)
        assert not second.done()
        assert api.book_calls == 1
        api.book_block.set()
        with pytest.raises(asyncio.CancelledError):
            await first
        result = await second
        assert result["status"] in {"booked", "already_booked"}
        assert api.book_calls == 1

    asyncio.run(scenario())


def test_cancelled_while_waiting_for_file_lock_releases_late_acquire(tmp_path):
    api = FakeLibraryClient()
    service = service_for(tmp_path, api)

    async def scenario():
        holder = await asyncio.to_thread(LibraryBookingLock(tmp_path).acquire)
        first = asyncio.create_task(
            service.book(
                room_id="r1",
                seat_id="s1",
                day=DATE,
                start_id="t1",
                end_id="e1",
            )
        )
        await asyncio.sleep(0.1)
        first.cancel()
        await asyncio.to_thread(holder.release)
        with pytest.raises(asyncio.CancelledError):
            await first
        assert api.book_calls == 0
        assert not service.receipts_path.exists()
        second = await asyncio.wait_for(
            service.book(
                room_id="r1",
                seat_id="s1",
                day=DATE,
                start_id="t1",
                end_id="e1",
            ),
            5,
        )
        assert second["status"] == "booked"
        assert api.book_calls == 1

    asyncio.run(scenario())


def test_clear_during_read_discards_result(tmp_path):
    api = FakeLibraryClient()
    service = service_for(tmp_path, api)

    async def scenario():
        api.filters_entered = asyncio.Event()
        api.filters_block = asyncio.Event()
        task = asyncio.create_task(service.filters())
        await asyncio.wait_for(api.filters_entered.wait(), 2)
        service.store.clear()
        api.filters_block.set()
        with pytest.raises(LibraryError) as error:
            await task
        assert error.value.code == "auth_required"
        assert service.store.load() is None

    asyncio.run(scenario())


def test_clear_during_adoption_rejects_late_token(tmp_path):
    api = FakeLibraryClient()
    service = service_for(tmp_path, api)

    async def scenario():
        api.user_entered = asyncio.Event()
        api.user_block = asyncio.Event()
        task = asyncio.create_task(service.adopt_seat_token("new-token"))
        await asyncio.wait_for(api.user_entered.wait(), 2)
        service.store.clear()
        api.user_block.set()
        with pytest.raises(LibraryError) as error:
            await task
        assert error.value.code == "auth_required"
        assert service.store.load() is None

    asyncio.run(scenario())


def test_rebind_requires_explicit_flag_and_stable_identity(tmp_path):
    api = FakeLibraryClient()
    service = service_for(tmp_path, api)
    other = LibraryUser(id="other-id", username="other-user", name="Other")

    async def scenario():
        refreshed = await service.adopt_seat_token("refreshed-token")
        assert refreshed["status"] == "ok"
        assert service.store.load().token.get_secret_value() == "refreshed-token"

        api.user_model = other
        with pytest.raises(LibraryError) as blocked:
            await service.adopt_seat_token("other-token")
        assert blocked.value.code == "already_bound"
        assert service.store.load().token.get_secret_value() == "refreshed-token"

        rebound = await service.adopt_seat_token("other-token", rebind=True)
        assert rebound["status"] == "ok"
        session = service.store.load()
        assert session.token.get_secret_value() == "other-token"
        assert session.identity_hash == identity_hash(other)

    asyncio.run(scenario())


def test_exchange_app_token_uses_post_and_verifies_identity(tmp_path):
    api = FakeLibraryClient()
    service = service_for(tmp_path, api)

    async def scenario():
        result = await service.adopt_app_token("synthetic-app-token")
        assert result["status"] == "ok"
        assert service.store.load().token.get_secret_value() == "exchanged-seat-token"
        assert api.exchange_calls == ["synthetic-app-token"]
        assert api.user_calls[-1] == "exchanged-seat-token"

    asyncio.run(scenario())


def test_identity_mismatch_blocks_query_and_write(tmp_path):
    api = FakeLibraryClient()
    api.user_model = LibraryUser(id="other-id", username="other-user", name="Other")
    service = service_for(tmp_path, api)

    async def scenario():
        with pytest.raises(LibraryError) as check_error:
            await service.check()
        assert check_error.value.code == "auth_required"
        with pytest.raises(LibraryError) as book_error:
            await service.book(
                room_id="r1",
                seat_id="s1",
                day=DATE,
                start_id="t1",
                end_id="e1",
            )
        assert book_error.value.code == "auth_required"
        assert api.book_calls == 0

    asyncio.run(scenario())


def test_unknown_post_result_can_be_confirmed_by_read_only_verification(tmp_path):
    api = FakeLibraryClient()
    service = service_for(tmp_path, api)

    async def slow_confirm_free_book(
        token: str,
        *,
        user: LibraryUser,
        day: str,
        seat_id: str,
        start_id: str,
        end_id: str,
    ) -> None:
        api.book_calls += 1
        api.reservations_items.append(
            Reservation(
                id="res-after-timeout",
                date=day,
                begin="08:00",
                end="10:00",
                location="3F-A01",
                status="RESERVE",
            )
        )
        raise LibraryError("upstream_error", "timeout", details={"timeout": True})

    api.free_book = slow_confirm_free_book

    async def scenario():
        result = await service.book(
            room_id="r1",
            seat_id="s1",
            day=DATE,
            start_id="t1",
            end_id="e1",
        )
        assert result["status"] == "booked"
        assert result["submitted"] is True
        assert result["verified"] is True
        assert result["reservation"]["reservation_id"] == "res-after-timeout"
        assert api.book_calls == 1

    asyncio.run(scenario())


def test_dpapi_hides_token_and_identity(tmp_path):
    store = make_store(tmp_path)
    put_session(store)
    encrypted = store.path.read_bytes()
    assert TOKEN.encode() not in encrypted
    assert USER.id.encode() not in encrypted
    assert USER.username.encode() not in encrypted
    loaded = store.load()
    assert loaded is not None
    assert loaded.token.get_secret_value() == TOKEN
    assert loaded.public()["identity_verified"] is True
    assert TOKEN not in json.dumps(loaded.public())


def test_error_payload_never_contains_token(tmp_path):
    api = FakeLibraryClient()
    api.book_error = LibraryError(
        "upstream_error", "http 500", details={"http_status": 500}
    )
    service = service_for(tmp_path, api)

    async def scenario():
        result = await service.book(
            room_id="r1",
            seat_id="s1",
            day=DATE,
            start_id="t1",
            end_id="e1",
        )
        serialized = json.dumps(result)
        assert TOKEN not in serialized
        assert USER.username not in serialized

    asyncio.run(scenario())
