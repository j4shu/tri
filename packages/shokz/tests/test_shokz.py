from pathlib import Path

import pytest
from shokz import cli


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

    files = cli.collect_music_files(tmp_path)

    assert [f.name for f in files] == ["1 - One.flac", "2 - Two.MP3", "10 - Ten.mp3"]


def test_collect_music_files_rejects_subfolders(tmp_path: Path) -> None:
    (tmp_path / "Disc 2").mkdir()
    with pytest.raises(cli.ShokzError, match="Disc 2"):
        cli.collect_music_files(tmp_path)


def test_list_devices_skips_boot_volume_and_files(tmp_path: Path) -> None:
    (tmp_path / "OpenSwim").mkdir()
    (tmp_path / "Macintosh HD").symlink_to("/")
    touch(tmp_path / ".DS_Store")

    assert cli.list_devices(tmp_path) == [tmp_path / "OpenSwim"]


def test_list_devices_missing_volumes_dir(tmp_path: Path) -> None:
    assert cli.list_devices(tmp_path / "nope") == []


def test_transfer_files_copies_in_order_into_album_folder(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    album = tmp_path / "Album"
    album.mkdir()
    files = [touch(album / f"{n} - Track.mp3", b"abc") for n in (1, 2)]
    device = tmp_path / "device"
    device.mkdir()

    failures = cli.transfer_files(files, album, device, delay=0)

    assert failures == 0
    assert sorted(p.name for p in (device / "Album").iterdir()) == [
        f.name for f in files
    ]
    out = capsys.readouterr().out
    assert out.index("[1/2]") < out.index("[2/2]")
    assert "Transferred 2 file(s)" in out


def test_transfer_files_counts_failures(tmp_path: Path) -> None:
    album = tmp_path / "Album"
    album.mkdir()
    device = tmp_path / "device"
    device.mkdir()

    failures = cli.transfer_files([album / "missing.mp3"], album, device, delay=0)

    assert failures == 1


def test_run_cancelled_copies_nothing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    device = tmp_path / "Volumes" / "OpenSwim"
    device.mkdir(parents=True)
    album = tmp_path / "Desktop" / "Album"
    album.mkdir(parents=True)
    touch(album / "1 - One.mp3")
    monkeypatch.setattr(cli, "VOLUMES", tmp_path / "Volumes")
    monkeypatch.setattr(cli.Path, "home", lambda: tmp_path)
    monkeypatch.setattr(cli, "list_devices", lambda: [device])
    monkeypatch.setattr(cli, "pick", lambda prompt, paths: paths[0])
    monkeypatch.setattr(cli, "confirm", lambda message: False)

    assert cli.run() == 0
    assert list(device.iterdir()) == []
