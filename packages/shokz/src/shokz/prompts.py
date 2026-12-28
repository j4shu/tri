import sys
from collections.abc import Callable
from pathlib import Path
from typing import NoReturn

from prompt_toolkit.application import Application
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.layout import HSplit, Layout
from prompt_toolkit.shortcuts import PromptSession
from prompt_toolkit.validation import Validator
from prompt_toolkit.widgets import CheckboxList, Label, RadioList

# Repo-root music/; this is packages/shokz/src/shokz/prompts.py
MUSIC_DIR = Path(__file__).resolve().parents[4] / "music"
ESC_TIMEOUT = 0.05  # prompt_toolkit waits 0.5 s by default before acting on Esc


class ShokzError(Exception):
    pass


class Cancelled(Exception):
    pass


def exit_with(run: Callable[[], int]) -> NoReturn:
    """Exit with run's code; errors print a message, Esc exits 0, Ctrl-C exits 1."""
    try:
        sys.exit(run())
    except ShokzError as e:
        sys.exit(f"Error: {e}")
    except Cancelled:
        print("Cancelled.")
        sys.exit(0)
    except KeyboardInterrupt:
        sys.exit("Cancelled.")


def _keys() -> KeyBindings:
    """Esc cancels the run (exit 0); Ctrl-C interrupts it (exit 1)."""
    kb = KeyBindings()

    # eager: fire on a bare Esc without waiting for an Esc-prefixed sequence
    @kb.add("escape", eager=True)
    def _cancel(event) -> None:
        event.app.exit(exception=Cancelled())

    @kb.add("c-c")
    def _interrupt(event) -> None:
        event.app.exit(exception=KeyboardInterrupt())

    return kb


def _run(kb: KeyBindings, *rows):
    app = Application(layout=Layout(HSplit(rows)), key_bindings=kb, full_screen=False)
    app.ttimeoutlen = ESC_TIMEOUT
    return app.run()


def pick[T](message: str, options: list[T]) -> T:
    """Arrows or j/k move, Enter selects."""
    menu = RadioList(values=[(o, str(o)) for o in options], select_on_focus=True)
    kb = _keys()

    # eager so it wins over the list's own enter binding
    @kb.add("enter", eager=True)
    def _done(event) -> None:
        event.app.exit(result=menu.current_value)

    return _run(kb, Label(message), menu)


def pick_many(message: str, paths: list[Path]) -> list[Path]:
    """Space toggles, Enter confirms once at least one is ticked."""
    checkboxes = CheckboxList(values=[(p, p.name) for p in paths])
    kb = _keys()

    @kb.add("enter", eager=True)
    def _done(event) -> None:
        if checkboxes.current_values:
            event.app.exit(result=checkboxes.current_values)

    return _run(kb, Label(message), checkboxes)


def confirm(message: str) -> None:
    """Return on Enter; Esc cancels and every other key is ignored."""
    kb = _keys()

    @kb.add("enter")
    def _yes(event) -> None:
        event.app.exit()

    _run(kb, Label(f"{message} (Enter/Esc)"))


def ask_music_dir() -> Path:
    """Enter on a non-folder keeps the text and shows an error below it."""
    session = PromptSession(
        key_bindings=_keys(),
        validator=Validator.from_callable(
            lambda text: Path(text).expanduser().is_dir(),
            error_message="Not a folder",
            move_cursor_to_end=True,
        ),
        validate_while_typing=False,
    )
    session.app.ttimeoutlen = ESC_TIMEOUT
    default = str(MUSIC_DIR)
    return Path(session.prompt("Music folder: ", default=default)).expanduser()
