# tri

My triathlon training tools in one `uv` workspace.

| Part                                         | What it does                                                                                                                                     | Run                  |
| -------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------ | -------------------- |
| [`coach`](coach)                             | Claude Code session that reads Intervals.icu via the [icuvisor](https://icuvisor.app) MCP server; `/analyze-day` writes a day report to `plans/` | `cd coach && claude` |
| [`packages/trainerday`](packages/trainerday) | Uploads the latest TrainerDay ride to Garmin Connect and waits for Intervals.icu to sync it                                                      | `just trainerday`    |
| [`packages/shokz`](packages/shokz)           | Copies albums to a Shokz OpenSwim in track order                                                                                                 | `just shokz`         |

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

3. Install dependencies and the pre-commit hook: `just setup`

## Development

`just` lists recipes. `just check` runs the prek hooks, `just test` runs pytest, `just fmt` fixes formatting. CI runs
`just check` and `just test` on every push and PR; Dependabot opens weekly grouped updates.
