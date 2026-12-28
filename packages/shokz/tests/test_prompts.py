from pathlib import Path

import pytest
from prompt_toolkit.application import create_app_session
from prompt_toolkit.input import create_pipe_input
from prompt_toolkit.output import DummyOutput
from shokz import prompts


@pytest.mark.parametrize(
    ("exc", "code"),
    [
        (prompts.ShokzError("boom"), "Error: boom"),
        (prompts.Cancelled(), 0),
        (KeyboardInterrupt(), "Cancelled."),
    ],
)
def test_exit_with_maps_errors_to_exit_codes(exc: BaseException, code) -> None:
    def run() -> int:
        raise exc

    with pytest.raises(SystemExit) as e:
        prompts.exit_with(run)
    assert e.value.code == code


def test_exit_with_returns_runs_code() -> None:
    with pytest.raises(SystemExit) as e:
        prompts.exit_with(lambda: 1)
    assert e.value.code == 1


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
    assert prompts.pick("Select", PATHS) == Path("/b")


def test_pick_many_ignores_enter_until_something_is_ticked(keys) -> None:
    keys("\r \r")
    assert prompts.pick_many("Select", PATHS) == [Path("/a")]


def test_confirm_ignores_other_keys_and_returns_on_enter(keys) -> None:
    keys("yn \r")
    assert prompts.confirm("Proceed?") is None


@pytest.mark.parametrize(
    "prompt",
    [
        lambda: prompts.pick("Select", PATHS),
        lambda: prompts.pick_many("Select", PATHS),
        lambda: prompts.confirm("Proceed?"),
        prompts.ask_music_dir,
    ],
)
def test_esc_cancels_every_prompt(keys, prompt) -> None:
    keys("\x1b")
    with pytest.raises(prompts.Cancelled):
        prompt()


def test_ask_music_dir_rejects_non_folder_then_accepts(keys, tmp_path: Path) -> None:
    # \x15 (Ctrl-U) clears the prefilled default
    keys(f"\x15{tmp_path}/nope\r\x15{tmp_path}\r")
    assert prompts.ask_music_dir() == tmp_path
