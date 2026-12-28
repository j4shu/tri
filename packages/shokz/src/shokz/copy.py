import os
import re
import shutil
import sys
import time
from pathlib import Path

import typer

from shokz.prompts import ShokzError, ask_music_dir, confirm, exit_with, pick, pick_many

VOLUMES = Path("/Volumes")
MUSIC_EXTENSIONS = {".mp3", ".m4a", ".flac", ".wav", ".ogg", ".wma", ".aac"}
DELAY_SECONDS = 0.1

app = typer.Typer(add_completion=False)


def natural_key(path: Path) -> list[int | str]:
    """Sort key that orders '2 - x' before '10 - x'."""
    return [int(p) if p.isdigit() else p for p in re.split(r"(\d+)", str(path))]


def list_devices(volumes: Path = VOLUMES) -> list[Path]:
    """Mounted volumes other than the boot disk, which macOS links to /."""
    if not volumes.is_dir():
        return []
    return sorted(
        p for p in volumes.iterdir() if p.is_dir() and os.path.realpath(p) != "/"
    )


def list_folders(directory: Path) -> list[Path]:
    try:
        return sorted(p for p in directory.iterdir() if p.is_dir())
    except OSError as e:
        raise ShokzError(f"Cannot read {directory}: {e}") from e


def collect_music_files(directory: Path) -> list[Path]:
    files = []
    for path in directory.iterdir():
        if path.is_dir():
            raise ShokzError(
                f"Album folder contains a subdirectory: '{path.name}'. "
                "Only flat folders are supported."
            )
        if path.is_file() and path.suffix.lower() in MUSIC_EXTENSIONS:
            files.append(path)
    return sorted(files, key=natural_key)


def transfer_albums(
    albums: list[tuple[Path, list[Path]]],
    target_root: Path,
    delay: float = DELAY_SECONDS,
) -> int:
    """Copy albums' files one at a time, in order; return the number that failed."""
    total = sum(len(files) for _, files in albums)
    total_bytes = 0
    failures = 0
    i = 0

    for album, files in albums:
        dest_dir = target_root / album.name
        dest_dir.mkdir(parents=True, exist_ok=True)
        print(f"{album.name}/")
        for file in files:
            i += 1
            print(f"[{i}/{total}] Copying: {file.name}")
            try:
                shutil.copyfile(file, dest_dir / file.name)
                total_bytes += file.stat().st_size
            except OSError as e:
                print(f"  Failed to copy {file}: {e}", file=sys.stderr)
                failures += 1
            # distinct write times make the device play tracks in copy order
            if i < total:
                time.sleep(delay)

    print()
    total_mb = total_bytes / (1024 * 1024)
    print(
        f"Done! Transferred {total - failures} file(s) from {len(albums)} "
        f"album(s) ({total_mb:.1f} MB) to {target_root}."
    )
    if failures:
        print(f"{failures} file(s) failed to copy.", file=sys.stderr)
    return failures


def run() -> int:
    devices = list_devices()
    if not devices:
        raise ShokzError(
            "No removable devices found. Connect your Shokz device and try again."
        )
    target = pick("Select Shokz device", devices)
    print(f"Selected device: {target}\n")

    music = ask_music_dir()
    print()
    folders = list_folders(music)
    if not folders:
        raise ShokzError(f"No folders found in {music}.")
    selected = pick_many(
        "Select albums (space toggles, enter confirms, esc cancels)", folders
    )
    print()

    albums = [(a, collect_music_files(a)) for a in sorted(selected, key=natural_key)]
    if empty := [a.name for a, files in albums if not files]:
        raise ShokzError(f"No music files in: {', '.join(empty)}")
    if existing := [a.name for a, _ in albums if (target / a.name).exists()]:
        raise ShokzError(f"Already on {target}: {', '.join(existing)}")

    for album, files in albums:
        print(f"{album.name}/")
        for f in files:
            print(f"  {f.name}")
    print()

    confirm("Proceed with transfer?")
    print()
    return 1 if transfer_albums(albums, target) else 0


@app.command()
def cli() -> None:
    """Copy albums from music/ to a Shokz OpenSwim in track order."""
    exit_with(run)
