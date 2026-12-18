import time
from collections.abc import Iterator
from datetime import UTC, datetime
from typing import Any

import pytest
from fit_tool import FitFile
from fit_tool.fit_file_builder import FitFileBuilder
from fit_tool.profile.messages.activity_message import ActivityMessage
from fit_tool.profile.messages.file_id_message import FileIdMessage
from fit_tool.profile.messages.session_message import SessionMessage
from fit_tool.profile.profile_type import FileType, Manufacturer, Sport, SubSport
from fit_tool.utils.conversions import to_seconds_since_1989_epoch
from trainerday import api, cli, garmin, intervals

START_MS = int(datetime(2026, 7, 1, 12, 0, tzinfo=UTC).timestamp() * 1000)


class FakeResponse:
    def __init__(self, json_data: Any = None, content: bytes = b"") -> None:
        self._json = json_data
        self.content = content

    def raise_for_status(self) -> None:
        pass

    def json(self) -> Any:
        return self._json


@pytest.fixture
def new_york_tz(monkeypatch: pytest.MonkeyPatch) -> Iterator[None]:
    monkeypatch.setenv("TZ", "America/New_York")
    time.tzset()
    yield
    monkeypatch.undo()
    time.tzset()


def build_fit(*, with_session: bool = True, with_activity: bool = True) -> bytes:
    builder = FitFileBuilder(auto_define=True)
    file_id = FileIdMessage()
    file_id.type = FileType.ACTIVITY
    file_id.manufacturer = Manufacturer.DEVELOPMENT.value
    file_id.time_created = START_MS
    builder.add(file_id)
    if with_session:
        session = SessionMessage()
        session.timestamp = START_MS
        session.start_time = START_MS
        session.sport = Sport.CYCLING
        session.sub_sport = SubSport.GENERIC
        builder.add(session)
    if with_activity:
        activity = ActivityMessage()
        activity.timestamp = START_MS
        activity.local_timestamp = to_seconds_since_1989_epoch(START_MS)
        activity.num_sessions = 1
        builder.add(activity)
    return builder.build().to_bytes()


def messages(fit_bytes: bytes, kind: type) -> list[Any]:
    fit = FitFile.from_bytes(fit_bytes)
    return [r.message for r in fit.records if isinstance(r.message, kind)]


def test_modify_fit_sets_virtual_activity_and_local_timestamp(
    new_york_tz: None,
) -> None:
    patched = garmin.modify_fit(build_fit())

    assert [s.sub_sport for s in messages(patched, SessionMessage)] == [
        SubSport.VIRTUAL_ACTIVITY.value
    ]
    # 12:00 UTC in July is 08:00 EDT (UTC-4)
    expected = to_seconds_since_1989_epoch(START_MS - 4 * 3600 * 1000)
    assert [a.local_timestamp for a in messages(patched, ActivityMessage)] == [expected]


@pytest.mark.parametrize(
    ("kwargs", "missing"),
    [({"with_session": False}, "session"), ({"with_activity": False}, "activity")],
)
def test_modify_fit_requires_messages(kwargs: dict[str, bool], missing: str) -> None:
    with pytest.raises(ValueError, match=f"No {missing} message"):
        garmin.modify_fit(build_fit(**kwargs))


def test_get_latest_trainerday_activity(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TRAINERDAY_API_KEY", "td-key")
    calls: list[dict[str, Any]] = []

    def fake_get(url: str, **kwargs: Any) -> FakeResponse:
        calls.append({"url": url, **kwargs})
        return FakeResponse({"data": [{"id": "a1", "name": "Sweet Spot"}]})

    monkeypatch.setattr(api.requests, "get", fake_get)

    assert api.get_latest_trainerday_activity() == {"id": "a1", "name": "Sweet Spot"}
    assert calls[0]["url"].endswith("/activities")
    assert calls[0]["headers"] == {"Authorization": "Bearer td-key"}
    assert calls[0]["params"] == {"page": 1, "pageSize": 1}


def test_get_latest_trainerday_activity_none(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TRAINERDAY_API_KEY", "td-key")
    monkeypatch.setattr(
        api.requests, "get", lambda url, **kw: FakeResponse({"data": []})
    )

    with pytest.raises(ValueError, match="No TrainerDay activities"):
        api.get_latest_trainerday_activity()


def test_download_trainerday_fit(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("TRAINERDAY_API_KEY", "td-key")
    urls: list[str] = []

    def fake_get(url: str, **kwargs: Any) -> FakeResponse:
        urls.append(url)
        return FakeResponse(content=b"FIT")

    monkeypatch.setattr(api.requests, "get", fake_get)

    assert api.download_trainerday_fit("a1") == b"FIT"
    assert urls == [f"{api.TRAINERDAY_API}/activities/a1/fit"]


def test_poll_intervals_icu_sync_finds_activity(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("INTERVALS_API_KEY", "icu-key")
    responses = iter(
        [
            FakeResponse([]),
            FakeResponse([{"id": "i1", "name": "Sweet Spot", "external_id": "42"}]),
        ]
    )
    calls: list[dict[str, Any]] = []

    def fake_get(url: str, **kwargs: Any) -> FakeResponse:
        calls.append(kwargs)
        return next(responses)

    monkeypatch.setattr(intervals.requests, "get", fake_get)
    monkeypatch.setattr(intervals.time, "sleep", lambda s: None)

    intervals.poll_intervals_icu_sync(42, "Sweet Spot")

    assert len(calls) == 2
    assert calls[0]["auth"] == ("API_KEY", "icu-key")


def test_poll_intervals_icu_sync_gives_up(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setenv("INTERVALS_API_KEY", "icu-key")
    monkeypatch.setattr(intervals.requests, "get", lambda url, **kw: FakeResponse([]))
    monkeypatch.setattr(intervals, "POLL_TIMEOUT", 0)

    intervals.poll_intervals_icu_sync(42, "Sweet Spot")

    assert "has not synced yet" in caplog.text


class FakeGarmin:
    def __init__(self, activities: list[dict[str, Any] | None]) -> None:
        self.activities = iter(activities)

    def get_last_activity(self) -> dict[str, Any] | None:
        return next(self.activities)


def test_poll_new_garmin_activity_waits_for_new_id(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(garmin.time, "sleep", lambda s: None)
    client: Any = FakeGarmin([{"activityId": 1}, {"activityId": 2}])

    new = garmin.poll_new_garmin_activity(client, {"activityId": 1})

    assert new == {"activityId": 2}


def test_poll_new_garmin_activity_times_out(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(garmin, "POLL_TIMEOUT", 0)
    client: Any = FakeGarmin([{"activityId": 1}])

    with pytest.raises(TimeoutError):
        garmin.poll_new_garmin_activity(client, {"activityId": 1})


def test_garmin_login_reuses_cached_session(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Any
) -> None:
    logins: list[str] = []

    class CachedGarmin:
        def login(self, tokenstore: str) -> None:
            logins.append(tokenstore)

    monkeypatch.setattr(garmin, "TOKENSTORE", tmp_path)
    monkeypatch.setattr(garmin, "Garmin", CachedGarmin)
    monkeypatch.setattr("builtins.input", lambda *a: pytest.fail("prompted for login"))

    assert isinstance(garmin.garmin_login(), CachedGarmin)
    assert logins == [str(tmp_path)]


def test_main_requires_api_keys_before_touching_garmin(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("TRAINERDAY_API_KEY", raising=False)
    monkeypatch.setenv("INTERVALS_API_KEY", "icu-key")
    monkeypatch.setattr(cli, "garmin_login", lambda: pytest.fail("logged in to Garmin"))

    with pytest.raises(RuntimeError, match="TRAINERDAY_API_KEY"):
        cli.main()


def test_main_uploads_renames_and_waits_for_sync(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("TRAINERDAY_API_KEY", "td-key")
    monkeypatch.setenv("INTERVALS_API_KEY", "icu-key")
    renamed: list[tuple[str, str]] = []
    synced: list[tuple[int, str]] = []

    class Client:
        def get_last_activity(self) -> dict[str, Any]:
            return {"activityId": 1}

        def import_activity(self, path: str) -> str:
            return "ok"

        def set_activity_name(self, activity_id: str, name: str) -> None:
            renamed.append((activity_id, name))

    monkeypatch.setattr(cli, "garmin_login", Client)
    monkeypatch.setattr(
        cli,
        "get_latest_trainerday_activity",
        lambda: {"id": "a1", "name": "Sweet Spot"},
    )
    monkeypatch.setattr(cli, "download_trainerday_fit", lambda activity_id: build_fit())
    monkeypatch.setattr(cli, "poll_new_garmin_activity", lambda **kw: {"activityId": 2})
    monkeypatch.setattr(
        cli,
        "poll_intervals_icu_sync",
        lambda **kw: synced.append(
            (kw["expected_activity_id"], kw["expected_activity_name"])
        ),
    )

    cli.main()

    assert renamed == [("2", "Sweet Spot")]
    assert synced == [(2, "Sweet Spot")]
