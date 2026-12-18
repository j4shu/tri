# shokz

Copies music to a Shokz device (e.g. the
[Shokz OpenSwim](https://shokz.com/products/openswim)) in a deterministic order.

## Why?

The OpenSwim plays files in the order they were written to the device. Dragging
an album onto it finishes the copies in random order, so the tracks play out of
order. See
[How to list the track order on OpenSwim](https://intl.help.shokz.com/s/article/How-to-list-the-track-order-on-OpenSwim-formerly-Xtrainerz-17).
This tool copies one file at a time, in track order, with a short pause between
files.

## Usage

From the repo root:

```
just shokz
```

1. **Select device**: a mounted volume in `/Volumes` (plug the device in first).
2. **Select folder**: an album folder on your Desktop.
3. **Confirm**: review the file list and start the transfer.

## Assumptions

- File names start with a track number, e.g. `1 - Song.mp3`, `2 - Song.mp3`;
  they're sorted naturally, so `10` comes after `9`.
- The album folder has no subfolders. Non-music files are skipped.
- macOS only.
