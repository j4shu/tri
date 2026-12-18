import os
import re
import shutil
import sys
import time
from pathlib import Path

from prompt_toolkit.shortcuts import choice, confirm

VOLUMES = Path("/Volumes")
MUSIC_EXTENSIONS = {".mp3", ".m4a", ".flac", ".wav", ".ogg", ".wma", ".aac"}
DELAY_SECONDS = 0.1


class ShokzError(Exception):
    pass


def natural_key(path: Path) -> list[int | str]:
    """Sort key that orders '2 - x' before '10 - x'."""
    return [int(p) if p.isdigit() else p for p in re.split(r"(\d+)", str(path))]


def pick(prompt: str, paths: list[Path]) -> Path:
    return choice(prompt, options=[(p, str(p)) for p in paths], default=paths[0])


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


def transfer_files(
    files: list[Path],
    source_root: Path,
    target_root: Path,
    delay: float = DELAY_SECONDS,
) -> int:
    """Copy files one at a time, in order; return the number that failed."""
    dest_dir = target_root / source_root.name
    dest_dir.mkdir(parents=True, exist_ok=True)
    total_bytes = 0
    failures = 0

    for i, file in enumerate(files, start=1):
        print(f"[{i}/{len(files)}] Copying: {file.name}")
        try:
            shutil.copyfile(file, dest_dir / file.name)
            total_bytes += file.stat().st_size
        except OSError as e:
            print(f"  Failed to copy {file}: {e}", file=sys.stderr)
            failures += 1
        # distinct write times make the device play tracks in copy order
        if i < len(files):
            time.sleep(delay)

    total_mb = total_bytes / (1024 * 1024)
    print(
        f"Done! Transferred {len(files) - failures} file(s) "
        f"({total_mb:.1f} MB) to {target_root}."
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

    desktop = Path.home() / "Desktop"
    folders = list_folders(desktop)
    if not folders:
        raise ShokzError(f"No folders found in {desktop}.")
    source = pick("Select album", folders)
    print(f"Selected album: {source}\n")

    files = collect_music_files(source)
    if not files:
        print(f"No music files found in '{source}'.")
        return 0
    print(f"Found {len(files)} music file(s) to transfer.\n")
    for f in files:
        print(f"  {f.name}")
    print()

    if not confirm("Proceed with transfer?"):
        print("Transfer cancelled.")
        return 0
    return 1 if transfer_files(files, source, target) else 0


def main() -> None:
    try:
        sys.exit(run())
    except ShokzError as e:
        sys.exit(f"Error: {e}")
    except KeyboardInterrupt:
        sys.exit("Cancelled.")
