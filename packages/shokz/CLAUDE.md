Copies an album folder from ~/Desktop to a Shokz OpenSwim one file at a time,
in natural track order, so the device plays it in order. See README.md.

- macOS only: devices are the mounted volumes in /Volumes except the boot disk.
- Prompts use prompt_toolkit (`choice`, `confirm`); tests patch `pick` and
  `confirm`, never drive a real terminal.
- Don't run it against a real device to test; `just test` covers the logic on
  tmp dirs.
