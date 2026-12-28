# tri

A collection of my triathlon training tools in one workspace.

## Usage

| Command               | What it does                                                                              |
| --------------------- | ----------------------------------------------------------------------------------------- |
| `just trainerday`     | Upload the latest TrainerDay ride to Garmin Connect and wait for Intervals.icu to sync it |
| `just ride`           | `just trainerday`, then `/analyze-day`                                                    |
| `just album <search>` | Download an album from YouTube Music into `music/`                                        |
| `just shokz`          | Copy albums from `music/` to a Shokz OpenSwim device                                      |

To chat with the coach, run `cd coach && claude`.

## Setup

Requirements: macOS, [uv](https://docs.astral.sh/uv/), [just](https://just.systems),
[Claude Code](https://code.claude.com).

1. Install icuvisor and store the Intervals.icu API key in the Keychain:

   ```
   curl -fsSL https://icuvisor.app/install.sh | INSTALL_DIR=~/.local/bin sh
   icuvisor setup
   ```

   Re-run the installer to upgrade.

2. Create `.env` (gitignored) at the repo root for trainerday:

   ```
   TRAINERDAY_API_KEY=<key>
   INTERVALS_ICU_API_KEY=<key>
   ```

## Development

Run `just setup` once per clone, and `just` for usage.
