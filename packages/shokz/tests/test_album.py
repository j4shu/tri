from pathlib import Path

import pytest
from shokz import album
from shokz.album import Album
from shokz.prompts import Cancelled, ShokzError
from typer.testing import CliRunner

SEARCH = "https://music.youtube.com/search?q=jpegmafia+offline%21#albums"
PAGES = {
    SEARCH: {
        "entries": [{"url": "mpre/lp"}, {"url": "mpre/empty"}, {"url": "mpre/off"}]
    },
    "mpre/lp": {
        "title": "Album - LP!",
        "webpage_url": "https://www.youtube.com/playlist?list=OLAK_lp",
        "entries": [{"title": "Intro", "channel": "JPEGMAFIA"}],
    },
    "mpre/empty": {"title": "Album - Gone", "webpage_url": "x", "entries": []},
    "mpre/off": {
        "title": "Album - OFFLINE!",
        "webpage_url": "https://www.youtube.com/playlist?list=OLAK_off",
        "entries": [
            {"title": "TRUST! (OFFLINE)", "channel": "JPEGMAFIA"},
            {"title": "WHAT KINDA RAPPIN' IS THIS?", "channel": "JPEGMAFIA"},
        ],
    },
}


@pytest.fixture
def setup_run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Fake YouTube pages, library in tmp_path, the 2nd result picked, prompts patched."""
    downloads: list[list[int] | None] = []

    def fake_download(a: Album, folder: Path, items=None) -> None:
        downloads.append(items)
        folder.mkdir(exist_ok=True)
        for i in items or [1]:  # the first pass misses track 2
            (folder / f"{i:02d} {a.tracks[i - 1]}.mp3").touch()

    monkeypatch.setattr(album, "_extract", lambda url, **opts: PAGES[url])
    monkeypatch.setattr(album, "MUSIC_DIR", tmp_path)
    monkeypatch.setattr(album, "pick", lambda message, options: options[1])
    monkeypatch.setattr(album, "confirm", lambda message: None)
    monkeypatch.setattr(album, "download", fake_download)
    return tmp_path, downloads


def test_search_strips_prefix_and_skips_empty_albums(setup_run) -> None:
    albums = album.search("jpegmafia offline!")
    assert [str(a) for a in albums] == [
        "LP! · JPEGMAFIA · 1 tracks",
        "OFFLINE! · JPEGMAFIA · 2 tracks",
    ]
    assert albums[1].url == "https://www.youtube.com/playlist?list=OLAK_off"


def test_folder_name_replaces_characters_files_cannot_hold() -> None:
    assert Album("A/B?", "X", "u", []).folder == "X - A⧸B？"


def test_run_downloads_picked_album_and_retries_missing_tracks(
    setup_run, capsys: pytest.CaptureFixture[str]
) -> None:
    library, downloads = setup_run
    assert album.run("jpegmafia offline!") == 0
    assert downloads == [None, [2]]
    assert sorted(p.name for p in (library / "JPEGMAFIA - OFFLINE!").iterdir()) == [
        "01 TRUST! (OFFLINE).mp3",
        "02 WHAT KINDA RAPPIN' IS THIS?.mp3",
    ]
    out = capsys.readouterr().out
    assert "https://www.youtube.com/playlist?list=OLAK_lp" in out
    assert "  02 WHAT KINDA RAPPIN' IS THIS?" in out


def test_run_returns_1_when_tracks_still_missing(
    setup_run, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(album, "download", lambda a, folder, items=None: None)
    assert album.run("jpegmafia offline!") == 1
    assert "Missing: 01 TRUST! (OFFLINE), 02 WHAT" in capsys.readouterr().err


def test_run_stops_if_album_already_in_library(setup_run) -> None:
    library, downloads = setup_run
    (library / "JPEGMAFIA - OFFLINE!").mkdir()
    with pytest.raises(ShokzError, match="Already in the library"):
        album.run("jpegmafia offline!")
    assert downloads == []


def test_run_cancelled_downloads_nothing(
    setup_run, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, downloads = setup_run

    def cancel(message: str) -> None:
        raise Cancelled

    monkeypatch.setattr(album, "confirm", cancel)
    with pytest.raises(Cancelled):
        album.run("jpegmafia offline!")
    assert downloads == []


def test_cli_requires_a_query() -> None:
    result = CliRunner().invoke(album.app, [])

    assert result.exit_code == 2
    assert "Missing argument" in result.output


def test_cli_joins_words_into_one_query(monkeypatch: pytest.MonkeyPatch) -> None:
    queries = []
    monkeypatch.setattr(album, "run", lambda q: queries.append(q) or 0)

    result = CliRunner().invoke(album.app, ["redveil", "learn 2 swim"])

    assert result.exit_code == 0
    assert queries == ["redveil learn 2 swim"]


def test_run_exits_1_when_youtube_lookup_fails(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fail(url: str, **opts) -> dict:
        raise album.DownloadError("offline")

    monkeypatch.setattr(album, "_extract", fail)

    assert album.run("x") == 1


def test_download_options(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    seen = {}

    class FakeYDL:
        def __init__(self, opts: dict) -> None:
            seen["opts"] = opts

        def __enter__(self):
            return self

        def __exit__(self, *exc) -> None:
            pass

        def download(self, urls: list[str]) -> None:
            seen["urls"] = urls

    monkeypatch.setattr(album, "YoutubeDL", FakeYDL)
    album.download(Album("T", "A", "https://x/list", []), tmp_path, [2, 5])
    opts = seen["opts"]
    assert seen["urls"] == ["https://x/list"]
    assert opts["outtmpl"] == "%(playlist_index)02d %(title)s.%(ext)s"
    assert opts["paths"] == {"home": str(tmp_path)}
    assert opts["playlist_items"] == "2,5"
    assert opts["noprogress"]
    assert opts["postprocessors"][0]["preferredcodec"] == "mp3"
