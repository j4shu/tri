from pathlib import Path

import pytest
from shokz import copy
from shokz.prompts import Cancelled, ShokzError
from typer.testing import CliRunner


def touch(path: Path, data: bytes = b"x") -> Path:
    path.write_bytes(data)
    return path


def test_collect_music_files_natural_order_and_filtering(tmp_path: Path) -> None:
    for name in [
        "10 - Ten.mp3",
        "2 - Two.MP3",
        "1 - One.flac",
        "cover.jpg",
        "notes.txt",
    ]:
        touch(tmp_path / name)

    files = copy.collect_music_files(tmp_path)

    assert [f.name for f in files] == ["1 - One.flac", "2 - Two.MP3", "10 - Ten.mp3"]


def test_collect_music_files_rejects_subfolders(tmp_path: Path) -> None:
    (tmp_path / "Disc 2").mkdir()
    with pytest.raises(ShokzError, match="Disc 2"):
        copy.collect_music_files(tmp_path)


def test_list_devices_skips_boot_volume_and_files(tmp_path: Path) -> None:
    (tmp_path / "OpenSwim").mkdir()
    (tmp_path / "Macintosh HD").symlink_to("/")
    touch(tmp_path / ".DS_Store")

    assert copy.list_devices(tmp_path) == [tmp_path / "OpenSwim"]


def test_list_devices_missing_volumes_dir(tmp_path: Path) -> None:
    assert copy.list_devices(tmp_path / "nope") == []


def test_transfer_albums_copies_in_order_into_album_folders(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    albums = []
    for name in ("A", "B"):
        album = tmp_path / name
        album.mkdir()
        albums.append((album, [touch(album / f"{n} - Track.mp3") for n in (1, 2)]))
    device = tmp_path / "device"
    device.mkdir()

    failures = copy.transfer_albums(albums, device, delay=0)

    assert failures == 0
    for album, files in albums:
        assert sorted(p.name for p in (device / album.name).iterdir()) == [
            f.name for f in files
        ]
    out = capsys.readouterr().out
    assert out.index("A/") < out.index("[2/4]") < out.index("B/") < out.index("[3/4]")
    assert "Transferred 4 file(s) from 2 album(s)" in out


def test_transfer_albums_counts_failures(tmp_path: Path) -> None:
    album = tmp_path / "Album"
    album.mkdir()
    device = tmp_path / "device"
    device.mkdir()

    failures = copy.transfer_albums([(album, [album / "missing.mp3"])], device, delay=0)

    assert failures == 1


@pytest.fixture
def setup_run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """Device, music folder with albums 'Album 10' and 'Album 2', all prompts patched."""
    device = tmp_path / "Volumes" / "OpenSwim"
    device.mkdir(parents=True)
    music = tmp_path / "music"
    for name in ("Album 10", "Album 2"):
        (music / name).mkdir(parents=True)
        touch(music / name / "1 - One.mp3")
    copied: list[list[tuple[Path, list[Path]]]] = []
    monkeypatch.setattr(copy, "list_devices", lambda: [device])
    monkeypatch.setattr(copy, "pick", lambda message, paths: paths[0])
    monkeypatch.setattr(copy, "ask_music_dir", lambda: music)
    monkeypatch.setattr(copy, "pick_many", lambda message, paths: paths)
    monkeypatch.setattr(copy, "confirm", lambda message: None)
    monkeypatch.setattr(
        copy, "transfer_albums", lambda albums, target: copied.append(albums) or 0
    )
    return device, music, copied


def test_run_copies_albums_in_natural_order(
    setup_run, capsys: pytest.CaptureFixture[str]
) -> None:
    _, music, copied = setup_run

    assert copy.run() == 0
    assert "Album 2/\n  1 - One.mp3\nAlbum 10/\n" in capsys.readouterr().out
    assert [a for a, _ in copied[0]] == [music / "Album 2", music / "Album 10"]


def test_run_cancelled_copies_nothing(
    setup_run, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, _, copied = setup_run

    def cancel(message: str) -> None:
        raise Cancelled

    monkeypatch.setattr(copy, "confirm", cancel)

    with pytest.raises(Cancelled):
        copy.run()
    assert copied == []


def test_run_stops_if_album_already_on_device(setup_run) -> None:
    device, _, copied = setup_run
    (device / "Album 2").mkdir()

    with pytest.raises(ShokzError, match="Already on .*Album 2"):
        copy.run()
    assert copied == []


def test_run_stops_on_album_without_music(setup_run) -> None:
    _, music, copied = setup_run
    (music / "Album 10" / "1 - One.mp3").unlink()

    with pytest.raises(ShokzError, match="No music files in: Album 10"):
        copy.run()
    assert copied == []


def test_cli_takes_no_arguments() -> None:
    result = CliRunner().invoke(copy.app, ["extra"])

    assert result.exit_code == 2
