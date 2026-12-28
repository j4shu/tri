import sys
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote_plus

from yt_dlp import YoutubeDL
from yt_dlp.utils import DownloadError, sanitize_filename

from shokz.cli import MUSIC_DIR, Cancelled, ShokzError, confirm, pick

SEARCH_URL = "https://music.youtube.com/search?q={}#albums"
RESULTS = 5
QUIET = {"quiet": True, "no_warnings": True}


@dataclass
class Album:
    title: str
    artist: str
    url: str
    tracks: list[str]

    def __str__(self) -> str:
        return f"{self.title} · {self.artist} · {len(self.tracks)} tracks"

    @property
    def folder(self) -> str:
        return sanitize_filename(f"{self.artist} - {self.title}")


def _extract(url: str, **opts) -> dict:
    with YoutubeDL({**QUIET, "extract_flat": "in_playlist", **opts}) as ydl:
        return ydl.extract_info(url, download=False)


def search(query: str) -> list[Album]:
    """Top YouTube Music album results, each resolved to its official playlist."""
    results = _extract(SEARCH_URL.format(quote_plus(query)), playlistend=RESULTS)
    albums = []
    for result in results["entries"]:
        info = _extract(result["url"])
        if not (entries := list(info["entries"])):
            continue
        albums.append(
            Album(
                title=info["title"].removeprefix("Album - "),
                artist=entries[0].get("channel") or "Unknown",
                url=info["webpage_url"],
                tracks=[e.get("title") or "?" for e in entries],
            )
        )
    return albums


def download(album: Album, folder: Path, items: list[int] | None = None) -> None:
    """Save tracks as 'NN title.mp3'; the NN prefix is the order `shokz` copies in."""
    opts = {
        **QUIET,
        "format": "bestaudio/best",
        "ignoreerrors": True,
        "noprogress": True,
        "outtmpl": "%(playlist_index)02d %(title)s.%(ext)s",
        "paths": {"home": str(folder)},
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "0",
            }
        ],
        "post_hooks": [lambda path: print(f"  {Path(path).name}")],
    }
    if items:
        opts["playlist_items"] = ",".join(map(str, items))
    with YoutubeDL(opts) as ydl:
        ydl.download([album.url])


def missing_tracks(album: Album, folder: Path) -> list[int]:
    names = [p.name for p in folder.glob("*.mp3")] if folder.is_dir() else []
    return [
        i
        for i in range(1, len(album.tracks) + 1)
        if not any(n.startswith(f"{i:02d} ") for n in names)
    ]


def run(query: str) -> int:
    if not query:
        raise ShokzError("Usage: just album <search words>")
    albums = search(query)
    if not albums:
        raise ShokzError(f"No albums found for '{query}'.")
    for i, a in enumerate(albums, 1):
        print(f"{i}. {a}\n   {a.url}")
    print()

    album = pick("Select album", albums)
    folder = MUSIC_DIR / album.folder
    if folder.exists():
        raise ShokzError(f"Already in the library: {folder.name}")
    print(f"{folder.name}/")
    for i, track in enumerate(album.tracks, 1):
        print(f"  {i:02d} {track}")
    print()

    confirm("Download?")
    print()
    download(album, folder)
    if missing := missing_tracks(album, folder):
        print(f"Retrying {len(missing)} track(s)...")
        download(album, folder, missing)
        missing = missing_tracks(album, folder)

    print(f"\nDone! {len(album.tracks) - len(missing)} track(s) in {folder}.")
    if missing:
        names = ", ".join(f"{i:02d} {album.tracks[i - 1]}" for i in missing)
        print(f"Missing: {names}", file=sys.stderr)
        return 1
    return 0


def main() -> None:
    try:
        sys.exit(run(" ".join(sys.argv[1:])))
    except ShokzError as e:
        sys.exit(f"Error: {e}")
    except DownloadError:
        sys.exit(1)  # yt-dlp has already printed the error
    except Cancelled:
        print("Cancelled.")
        sys.exit(0)
    except KeyboardInterrupt:
        sys.exit("Cancelled.")
