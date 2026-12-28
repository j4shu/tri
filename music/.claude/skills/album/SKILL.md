---
name: album
description:
  Find an album's official audio-only YouTube playlist, then rename and file the user's downloads of it into an "Artist
  - Album" folder.
argument-hint: <artist> - <album>
disable-model-invocation: true
---

# /album

Arguments: `$ARGUMENTS`, as `<artist> - <album>`. One album per run. The library is `albums/` in the current folder
(`music/`, gitignored): new downloads land there and album folders go there. Never touch existing album folders.

## 1. Find the official playlist

Use the Playwright MCP browser tools (`mcp__playwright__*`, load them with ToolSearch).

1. Open `https://music.youtube.com/search?q=<artist>+<album>` and collect the `a[href*="browse/MPRE"]` links. Pick the
   result whose card says **Album** by the right artist. If that misses, open the artist's channel page
   (`a[href*="channel/UC"]`) and look through its releases.
2. Open that `browse/MPRE...` link. It redirects to `playlist?list=OLAK5uy_...`, which is the official album playlist.
   Read the header (artist, year, song count, length) and every `ytmusic-responsive-list-item-renderer` row (number,
   title, featured artists, length). Rows with no number still belong to the album: number them by their place in the
   list.
3. Open `https://www.youtube.com/playlist?list=<same OLAK id>` and check that its video count matches the song count.
4. If no official Album result exists, say so and stop. Don't fall back to fan-made playlists.

Reply with the `https://www.youtube.com/playlist?list=OLAK5uy_...` link, the numbered tracklist, and any count mismatch.
Then wait for the user to say they've downloaded it.

## 2. File the downloads

When the user says "downloaded":

1. Folder: `<Artist> - <Album>`, spelled the way YouTube Music spells it. If it already exists, stop and tell the user.
2. List the new `.mp3` files directly in `albums/`. Downloads are usually named `NA <title>.mp3`. Match each file to a
   track by title, ignoring the `NA ` prefix, case, and `(feat. ...)` parts.
3. New name: `NN <title> (feat. <artists>).mp3`. Use a two-digit track number and the YouTube Music title. The feature
   goes last, after tags like `(OFFLINE)`. An `X & Y` credit on a track becomes `(feat. Y)`. Keep the stand-in
   characters the download used where a title has `?` or `/` (`？`, `⧸`). `/` can never appear in a file name.
4. Show the plan as `old name -> new name`. Put files that match no track, and tracks with no file, in a separate list.
   Those are not moved. Wait for the user's OK.
5. On OK, `mkdir` the folder and `mv -n` each file. Then list the folder and its file count, plus any `NA ` files left
   in `albums/`.
