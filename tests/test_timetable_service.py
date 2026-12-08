from __future__ import annotations

import asyncio
from datetime import date, timedelta

import pytest
from pydantic import SecretStr

from upc_mcp.errors import CLOSED_SOURCE_CODE
from upc_mcp.timetable_protocol import (
    TimetableCookie,
    TimetableError,
    TimetableIndex,
    TimetableMeeting,
    TimetableTerm,
    TimetableWeek,
)
from upc_mcp.timetable_service import TimetableService
from upc_mcp.timetable_store import TimetableAuthLock, TimetableSession, TimetableStore

TERM = TimetableTerm(
    year="2026-2027",
    term="1",
    startday=date(2026, 9, 6),
    total_weeks=18,
    id="1",
    label="2026-2027-1",
)


def week_dates(week: int) -> tuple[date, ...]:
    start = TERM.startday + timedelta(days=(week - 1) * 7)
    return tuple(start + timedelta(days=offset) for offset in range(7))


def make_index(current_week: int = 8) -> TimetableIndex:
    return TimetableIndex(
        terms=(TERM,),
        current_year="2026-2027",
        current_term="1",
        current_week=current_week,
        current_weekdays=week_dates(current_week),
        current_weekday=7,
    )


def make_meeting(
    course_name: str,
    weekday: int,
    start_period: int,
    end_period: int,
    week: int,
    *,
    course_id: str | None = None,
    teacher: str | None = "合成教师",
    location: str | None = "合成教室",
) -> TimetableMeeting:
    periods = tuple(range(start_period, end_period + 1))
    return TimetableMeeting(
        course_name=course_name,
        weekday=weekday,
        start_period=start_period,
        end_period=end_period,
        periods=periods,
        source_periods=periods,
        weeks=(week,),
        week_label=str(week),
        teacher=teacher,
        location=location,
        course_id=course_id,
        week_type="0",
        order=start_period,
        total_length=len(periods),
        lessons=f"{start_period:02d}{end_period:02d}",
        course_time=f"{8 + start_period:02d}:00-{9 + end_period:02d}:40",
        sections_source="lessons",
    )


def default_week(term: TimetableTerm, week: int) -> TimetableWeek:
    dates = week_dates(week)
    if week == 8:
        meetings = (
            make_meeting("合成高数", 7, 1, 2, 8, course_id="c-math"),
            make_meeting("合成英语", 1, 3, 4, 8, course_id="c-eng"),
        )
    elif week == 9:
        meetings = ()
    elif week == 10:
        meetings = (
            make_meeting("合成课程甲", 1, 1, 2, 10, course_id="c1"),
            make_meeting("合成课程乙", 2, 1, 2, 10, course_id="c2"),
            make_meeting("合成课程丙", 2, 3, 4, 10, course_id="c3"),
            make_meeting("合成课程丁", 4, 1, 2, 10, course_id="c4"),
            make_meeting("合成课程戊", 4, 5, 6, 10, course_id="c5"),
            make_meeting("合成课程己", 5, 1, 2, 10, course_id="c6"),
            make_meeting("合成课程乙", 5, 3, 4, 10, course_id="c2"),
        )
    else:
        meetings = ()
    return TimetableWeek(term=term, week=week, dates=dates, meetings=meetings)


def cookie(value: str = "synthetic-cookie") -> TimetableCookie:
    return TimetableCookie(
        name="SESSION",
        value=SecretStr(value),
        domain="closed-source.invalid",
    )


def seed(store: TimetableStore, *, state: str = "stored") -> TimetableSession:
    session = TimetableSession(
        cookies=[cookie()],
        state=state,
        source="normal_browser_login",
    )
    store.replace(session)
    return session


class FakeTimetableClient:
    def __init__(
        self,
        *,
        index: TimetableIndex | None = None,
        index_error: Exception | None = None,
        week_fn=None,
    ) -> None:
        self._index = index or make_index()
        self._index_error = index_error
        self._week_fn = week_fn or default_week
        self.index_calls = 0
        self.week_calls: list[int] = []

    async def get_index(self) -> TimetableIndex:
        self.index_calls += 1
        if self._index_error is not None:
            raise self._index_error
        return self._index

    async def get_week(self, selected: TimetableTerm, week: int) -> TimetableWeek:
        self.week_calls.append(week)
        result = self._week_fn(selected, week)
        if asyncio.iscoroutine(result):
            return await result
        return result


def make_service(
    tmp_path,
    client: FakeTimetableClient | None = None,
    *,
    state: str = "stored",
) -> TimetableService:
    store = TimetableStore(tmp_path)
    seed(store, state=state)
    fake = client or FakeTimetableClient()
    return TimetableService(store, client_factory=lambda _cookies: fake)


def run(coro):
    return asyncio.run(coro)


def test_real_timetable_client_fails_closed(tmp_path):
    store = TimetableStore(tmp_path)
    seed(store)
    service = TimetableService(store)
    with pytest.raises(TimetableError) as caught:
        run(service.terms())
    assert caught.value.code == CLOSED_SOURCE_CODE


def test_terms_and_week_payload(tmp_path):
    service = make_service(tmp_path)
    terms = run(service.terms())
    assert terms["status"] == "ok"
    assert terms["terms"][0]["year"] == "2026-2027"
    assert terms["terms"][0]["term"] == "1"

    week = run(service.week("2026-2027", "1", 8))
    assert week["status"] == "ok"
    assert week["week"] == 8
    assert week["counts"]["total"] == 2
    assert week["courses"][0]["date"] == "2026-10-25"


def test_week_dates_follow_iso_weekday_not_sunday_array_index(tmp_path):
    service = make_service(tmp_path)
    week = run(service.week("2026-2027", "1", 8))
    dates = week["weekdays"]
    sunday_courses = [c for c in week["courses"] if c["weekday"] == 7]
    assert sunday_courses
    for course in sunday_courses:
        assert date.fromisoformat(course["date"]).isoweekday() == 7
        assert course["date"] == dates[0]


def test_range_crosses_weeks_and_returns_every_instance(tmp_path):
    service = make_service(tmp_path)
    payload = run(service.range("2026-2027", "1", "2026-10-25", "2026-11-01"))
    assert payload["status"] == "ok"
    assert payload["range"]["weeks"] == [8, 9]
    assert payload["counts"]["total"] == 2
    for course in payload["courses"]:
        assert any(
            date.fromisoformat(day["date"]).isoweekday() == course["weekday"]
            for day in payload["days"]
        )


def test_range_empty_week_is_complete_empty(tmp_path):
    payload = run(
        make_service(tmp_path).range("2026-2027", "1", "2026-11-01", "2026-11-07")
    )
    assert payload["status"] == "empty"
    assert payload["courses"] == []
    assert payload["counts"]["total"] == payload["counts"]["returned"] == 0
    assert payload["counts"]["complete"] is True
    assert payload["range"]["complete"] is True


def test_range_fails_when_required_week_fails(tmp_path):
    def fail_week_8(selected: TimetableTerm, week: int) -> TimetableWeek:
        if week == 8:
            raise TimetableError("upstream_error", "upstream failure")
        return default_week(selected, week)

    service = make_service(tmp_path, FakeTimetableClient(week_fn=fail_week_8))
    with pytest.raises(TimetableError) as caught:
        run(service.range("2026-2027", "1", "2026-10-25", "2026-11-01"))
    assert caught.value.code == "upstream_error"


def test_range_rejects_unbounded_or_invalid_dates(tmp_path):
    fake = FakeTimetableClient()
    service = make_service(tmp_path, fake)
    with pytest.raises(TimetableError) as caught:
        run(service.range("2026-2027", "1", "2026-10-25", "2026-11-08"))
    assert caught.value.code == "invalid_input"
    with pytest.raises(TimetableError) as caught:
        run(service.range("2026-2027", "1", "2026/10/25", "2026-10-31"))
    assert caught.value.code == "invalid_input"
    assert fake.index_calls == 0


def test_range_real_case_shape_returns_all_instances(tmp_path):
    payload = run(
        make_service(tmp_path).range("2026-2027", "1", "2026-11-08", "2026-11-14")
    )
    assert payload["status"] == "ok"
    assert payload["range"]["weeks"] == [10]
    assert payload["range"]["complete"] is True
    assert payload["counts"]["total"] == payload["counts"]["returned"] == 7
    assert payload["counts"]["unique_courses"] == 6
    assert [course["date"] for course in payload["courses"]] == [
        "2026-11-09",
        "2026-11-10",
        "2026-11-10",
        "2026-11-12",
        "2026-11-12",
        "2026-11-13",
        "2026-11-13",
    ]
    assert len({course["instance_id"] for course in payload["courses"]}) == 7
    repeated = [course for course in payload["courses"] if course["course_name"] == "合成课程乙"]
    assert len(repeated) == 2
    assert repeated[0]["date"] != repeated[1]["date"]
    assert repeated[0]["instance_id"] != repeated[1]["instance_id"]


def test_empty_week_is_empty_status(tmp_path):
    service = make_service(tmp_path)
    payload = run(service.week("2026-2027", "1", 9))
    assert payload["status"] == "empty"
    assert payload["courses"] == []


def test_unknown_term_and_week_are_invalid_input(tmp_path):
    service = make_service(tmp_path)
    with pytest.raises(TimetableError) as caught:
        run(service.week("2025-2026", "1", 8))
    assert caught.value.code == "invalid_input"
    with pytest.raises(TimetableError) as caught:
        run(service.week("2026-2027", "1", 31))
    assert caught.value.code == "invalid_input"
    with pytest.raises(TimetableError) as caught:
        run(service.week("2026-2027", "1", 25))
    assert caught.value.code == "invalid_input"


def test_wrong_week_dates_are_schema_changed_and_session_stays_stored(tmp_path):
    def bad_dates(selected: TimetableTerm, week: int) -> TimetableWeek:
        return TimetableWeek(
            term=selected,
            week=week,
            dates=(date(2026, 10, 26), date(2026, 10, 27)),
            meetings=(make_meeting("合成高数", 7, 1, 2, week),),
        )

    service = make_service(tmp_path, FakeTimetableClient(week_fn=bad_dates))
    with pytest.raises(TimetableError) as caught:
        run(service.week("2026-2027", "1", 8))
    assert caught.value.code == "schema_changed"
    assert service.store.load().state == "stored"


def test_10013_marks_expired(tmp_path):
    service = make_service(
        tmp_path,
        FakeTimetableClient(index_error=TimetableError("auth_expired", "expired")),
    )
    with pytest.raises(TimetableError) as caught:
        run(service.terms())
    assert caught.value.code == "auth_expired"
    assert service.store.load().state == "auth_expired"


def test_403_does_not_mark_expired(tmp_path):
    service = make_service(
        tmp_path,
        FakeTimetableClient(index_error=TimetableError("upstream_error", "forbidden")),
    )
    with pytest.raises(TimetableError) as caught:
        run(service.terms())
    assert caught.value.code == "upstream_error"
    assert service.store.load().state == "stored"


def test_clear_during_network_discards_result(tmp_path):
    started = asyncio.Event()
    release = asyncio.Event()

    async def slow_week(selected: TimetableTerm, week: int) -> TimetableWeek:
        started.set()
        await release.wait()
        return default_week(selected, week)

    service = make_service(tmp_path, FakeTimetableClient(week_fn=slow_week))

    async def scenario():
        task = asyncio.create_task(service.week("2026-2027", "1", 8))
        await asyncio.wait_for(started.wait(), 2)
        await service.clear()
        release.set()
        with pytest.raises(TimetableError) as caught:
            await task
        return caught.value

    error = asyncio.run(scenario())
    assert error.code == "auth_required"
    assert run(service.status())["session"] is None


def test_no_session_is_auth_required_and_status_does_not_network(tmp_path):
    store = TimetableStore(tmp_path)
    service = TimetableService(store)
    assert run(service.status())["status"] == "auth_required"
    with pytest.raises(TimetableError) as caught:
        run(service.terms())
    assert caught.value.code == "auth_required"


def test_unverified_session_requires_check(tmp_path):
    service = make_service(tmp_path, state="unverified")
    with pytest.raises(TimetableError) as caught:
        run(service.terms())
    assert caught.value.code == "auth_required"
    checked = run(service.check())
    assert checked["status"] == "ok"
    assert checked["session"]["state"] == "stored"


def test_adopt_candidate_verifies_and_saves(tmp_path):
    store = TimetableStore(tmp_path)
    candidate = tmp_path / "candidate.dpapi"
    TimetableStore.write_candidate(candidate, [cookie()])
    service = TimetableService(store, client_factory=lambda _c: FakeTimetableClient())
    payload = run(service.adopt_candidate(candidate))
    assert payload["status"] == "ok"
    assert payload["session"]["state"] == "stored"
    assert store.load() is not None


def test_clear_payload(tmp_path):
    service = make_service(tmp_path)
    payload = run(service.clear())
    assert payload["status"] == "ok"
    assert payload["local_session_removed"] is True
    assert payload["remote_session_revoked"] is False
    assert payload["session"] is None


def test_slow_week_does_not_block_terms_or_status(tmp_path):
    started = asyncio.Event()
    release = asyncio.Event()

    async def slow_week(selected: TimetableTerm, week: int) -> TimetableWeek:
        started.set()
        await release.wait()
        return default_week(selected, week)

    service = make_service(tmp_path, FakeTimetableClient(week_fn=slow_week))

    async def scenario():
        slow_task = asyncio.create_task(service.week("2026-2027", "1", 8))
        await asyncio.wait_for(started.wait(), 2)
        status = await asyncio.wait_for(service.status(), 2)
        terms = await asyncio.wait_for(service.terms(), 2)
        release.set()
        week = await slow_task
        return status, terms, week

    status, terms, week = asyncio.run(scenario())
    assert status["status"] == "ok"
    assert terms["status"] == "ok"
    assert week["status"] == "ok"


def test_status_without_session_does_not_construct_network_client(tmp_path):
    constructed = False

    def factory(_cookies):
        nonlocal constructed
        constructed = True
        raise AssertionError("client must not be built")

    store = TimetableStore(tmp_path)
    service = TimetableService(store, client_factory=factory)
    assert run(service.status())["status"] == "auth_required"
    assert constructed is False


def test_reads_and_clear_do_not_wait_for_auth_file_lock(tmp_path):
    service = make_service(tmp_path)
    holder = TimetableAuthLock(tmp_path, timeout=0.2).acquire()
    try:
        assert run(asyncio.wait_for(service.terms(), 2))["status"] == "ok"
        assert run(asyncio.wait_for(service.clear(), 2))["status"] == "ok"
    finally:
        holder.release()


def test_initial_adoption_fails_if_cleared_during_verification(tmp_path):
    started = asyncio.Event()
    release = asyncio.Event()

    class SlowIndexClient(FakeTimetableClient):
        async def get_index(self) -> TimetableIndex:
            started.set()
            await release.wait()
            return await super().get_index()

    store = TimetableStore(tmp_path)
    candidate = tmp_path / "candidate.dpapi"
    TimetableStore.write_candidate(candidate, [cookie()])
    service = TimetableService(store, client_factory=lambda _c: SlowIndexClient())

    async def scenario():
        task = asyncio.create_task(service.adopt_candidate(candidate))
        await asyncio.wait_for(started.wait(), 2)
        await service.clear()
        release.set()
        with pytest.raises(TimetableError) as caught:
            await task
        return caught.value

    error = asyncio.run(scenario())
    assert error.code == "auth_required"
    assert run(service.status())["session"] is None
    assert store.generation() == 1


def test_late_adoption_loses_to_another_process_rebind(tmp_path):
    started = asyncio.Event()
    release = asyncio.Event()

    class SlowIndexClient(FakeTimetableClient):
        async def get_index(self) -> TimetableIndex:
            started.set()
            await release.wait()
            return await super().get_index()

    store = TimetableStore(tmp_path)
    original = seed(store)
    candidate = tmp_path / "candidate.dpapi"
    TimetableStore.write_candidate(candidate, [cookie("late")])
    service = TimetableService(store, client_factory=lambda _c: SlowIndexClient())

    async def scenario():
        task = asyncio.create_task(service.adopt_candidate(candidate, rebind=True))
        await asyncio.wait_for(started.wait(), 2)
        winner = TimetableSession(
            cookies=[cookie("winner")],
            state="stored",
            source="normal_browser_login",
        )
        store.replace(winner, expected_revision=original.revision)
        release.set()
        with pytest.raises(TimetableError) as caught:
            await task
        return caught.value, winner.revision

    error, winner_revision = asyncio.run(scenario())
    assert error.code == "auth_required"
    assert store.load().revision == winner_revision


def test_clear_during_browser_wait_invalidates_login(tmp_path, monkeypatch):
    started = asyncio.Event()
    release = asyncio.Event()

    async def fake_browser_login(profile_dir, *, wait_seconds):
        started.set()
        await release.wait()
        return TimetableSession(
            cookies=[cookie()],
            state="unverified",
            source="normal_browser_login",
        )

    monkeypatch.setattr("upc_mcp.timetable_service.browser_login", fake_browser_login)
    store = TimetableStore(tmp_path)
    service = TimetableService(store, client_factory=lambda _c: FakeTimetableClient())

    async def scenario():
        task = asyncio.create_task(service.login(tmp_path / "profile"))
        await asyncio.wait_for(started.wait(), 2)
        await service.clear()
        release.set()
        with pytest.raises(TimetableError) as caught:
            await task
        return caught.value

    error = asyncio.run(scenario())
    assert error.code == "auth_required"
    assert store.load() is None


def test_existing_session_requires_rebind_before_browser_wait(tmp_path, monkeypatch):
    called = False

    async def fake_browser_login(profile_dir, *, wait_seconds):
        nonlocal called
        called = True
        raise AssertionError("browser must not start")

    monkeypatch.setattr("upc_mcp.timetable_service.browser_login", fake_browser_login)
    store = TimetableStore(tmp_path)
    seed(store)
    service = TimetableService(store)

    async def scenario():
        with pytest.raises(TimetableError) as caught:
            await service.login(tmp_path / "profile")
        return caught.value

    error = asyncio.run(scenario())
    assert error.code == "already_configured"
    assert called is False


def test_expired_session_can_be_refreshed_without_rebind(tmp_path, monkeypatch):
    store = TimetableStore(tmp_path)
    old = seed(store, state="auth_expired")

    async def fake_browser_login(profile_dir, *, wait_seconds):
        return TimetableSession(
            cookies=[cookie()],
            state="unverified",
            source="normal_browser_login",
        )

    monkeypatch.setattr("upc_mcp.timetable_service.browser_login", fake_browser_login)
    service = TimetableService(store, client_factory=lambda _c: FakeTimetableClient())
    payload = asyncio.run(service.login(tmp_path / "profile"))
    assert payload["status"] == "ok"
    current = store.load()
    assert current is not None
    assert current.state == "stored"
    assert current.revision != old.revision


def test_cancel_while_waiting_for_auth_lock_releases_late_handle(tmp_path, monkeypatch):
    async def fake_browser_login(profile_dir, *, wait_seconds):
        raise AssertionError("browser_login must not run when cancelled during lock wait")

    monkeypatch.setattr("upc_mcp.timetable_service.browser_login", fake_browser_login)
    store = TimetableStore(tmp_path)
    service = TimetableService(store, auth_lock_timeout=5.0)
    holder = TimetableAuthLock(tmp_path, timeout=0.5).acquire()

    async def scenario():
        task = asyncio.create_task(service.login(tmp_path / "profile"))
        await asyncio.sleep(0.1)
        task.cancel()
        await asyncio.to_thread(holder.release)
        with pytest.raises(asyncio.CancelledError):
            await task
        # Lock must be clean and immediately reacquirable.
        reacquired = await asyncio.to_thread(TimetableAuthLock(tmp_path, timeout=0.5).acquire)
        reacquired.release()

    asyncio.run(scenario())


def test_cancel_after_auth_lock_acquired_releases_it(tmp_path, monkeypatch):
    entered = asyncio.Event()
    gate = asyncio.Event()

    async def slow_browser_login(profile_dir, *, wait_seconds):
        entered.set()
        await gate.wait()
        return TimetableSession(
            cookies=[cookie()],
            state="unverified",
            source="normal_browser_login",
        )

    monkeypatch.setattr("upc_mcp.timetable_service.browser_login", slow_browser_login)
    store = TimetableStore(tmp_path)
    service = TimetableService(store, auth_lock_timeout=1.0)

    async def scenario():
        task = asyncio.create_task(service.login(tmp_path / "profile"))
        await asyncio.wait_for(entered.wait(), 2)
        task.cancel()
        with pytest.raises(asyncio.CancelledError):
            await task
        reacquired = await asyncio.to_thread(TimetableAuthLock(tmp_path, timeout=0.5).acquire)
        reacquired.release()

    asyncio.run(scenario())
