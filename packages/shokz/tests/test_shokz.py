from pathlib import Path

import pytest
from prompt_toolkit.application import create_app_session
from prompt_toolkit.input import create_pipe_input
from prompt_toolkit.output import DummyOutput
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

    failures = cli.transfer_albums(albums, device, delay=0)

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

    failures = cli.transfer_albums([(album, [album / "missing.mp3"])], device, delay=0)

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
    monkeypatch.setattr(cli, "list_devices", lambda: [device])
    monkeypatch.setattr(cli, "pick", lambda message, paths: paths[0])
    monkeypatch.setattr(cli, "ask_music_dir", lambda: music)
    monkeypatch.setattr(cli, "pick_many", lambda message, paths: paths)
    monkeypatch.setattr(cli, "confirm", lambda message: None)
    monkeypatch.setattr(
        cli, "transfer_albums", lambda albums, target: copied.append(albums) or 0
    )
    return device, music, copied


def test_run_copies_albums_in_natural_order(
    setup_run, capsys: pytest.CaptureFixture[str]
) -> None:
    _, music, copied = setup_run

    assert cli.run() == 0
    assert "Album 2/\n  1 - One.mp3\nAlbum 10/\n" in capsys.readouterr().out
    assert [a for a, _ in copied[0]] == [music / "Album 2", music / "Album 10"]


def test_run_cancelled_copies_nothing(
    setup_run, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, _, copied = setup_run

    def cancel(message: str) -> None:
        raise cli.Cancelled

    monkeypatch.setattr(cli, "confirm", cancel)

    with pytest.raises(cli.Cancelled):
        cli.run()
    assert copied == []


def test_main_exits_0_on_cancel_and_1_on_interrupt(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    for exc, code in ((cli.Cancelled, 0), (KeyboardInterrupt, "Cancelled.")):

        def raise_(exc=exc) -> int:
            raise exc

        monkeypatch.setattr(cli, "run", raise_)
        with pytest.raises(SystemExit) as e:
            cli.main()
        assert e.value.code == code
    assert "Cancelled." in capsys.readouterr().out


def test_run_stops_if_album_already_on_device(setup_run) -> None:
    device, _, copied = setup_run
    (device / "Album 2").mkdir()

    with pytest.raises(cli.ShokzError, match="Already on .*Album 2"):
        cli.run()
    assert copied == []


def test_run_stops_on_album_without_music(setup_run) -> None:
    _, music, copied = setup_run
    (music / "Album 10" / "1 - One.mp3").unlink()

    with pytest.raises(cli.ShokzError, match="No music files in: Album 10"):
        cli.run()
    assert copied == []


@pytest.fixture
def keys():
    """Feed keystrokes to the prompts through a pipe instead of a terminal."""
    with (
        create_pipe_input() as pipe,
        create_app_session(input=pipe, output=DummyOutput()),
    ):
        yield pipe.send_text


PATHS = [Path("/a"), Path("/b")]


def test_pick_moves_with_j_and_selects_with_enter(keys) -> None:
    keys("j\r")
    assert cli.pick("Select", PATHS) == Path("/b")


def test_pick_many_ignores_enter_until_something_is_ticked(keys) -> None:
    keys("\r \r")
    assert cli.pick_many("Select", PATHS) == [Path("/a")]


def test_confirm_ignores_other_keys_and_returns_on_enter(keys) -> None:
    keys("yn \r")
    assert cli.confirm("Proceed?") is None


@pytest.mark.parametrize(
    "prompt",
    [
        lambda: cli.pick("Select", PATHS),
        lambda: cli.pick_many("Select", PATHS),
        lambda: cli.confirm("Proceed?"),
        cli.ask_music_dir,
    ],
)
def test_esc_cancels_every_prompt(keys, prompt) -> None:
    keys("\x1b")
    with pytest.raises(cli.Cancelled):
        prompt()


def test_ask_music_dir_rejects_non_folder_then_accepts(keys, tmp_path: Path) -> None:
    # \x15 (Ctrl-U) clears the prefilled default
    keys(f"\x15{tmp_path}/nope\r\x15{tmp_path}\r")
    assert cli.ask_music_dir() == tmp_path
