# tri

My triathlon training tools in one `uv` workspace.

| Part                                         | What it does                                                                                                                                                  | Run                  |
| -------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------- |
| [`coach`](coach)                             | Claude Code session that reads intervals.icu via the [icuvisor](https://icuvisor.app) MCP server; `/analyze-day [YYYY-MM-DD]` writes a day report to `plans/` | `cd coach && claude` |
| [`packages/trainerday`](packages/trainerday) | Uploads the latest TrainerDay indoor ride to Garmin Connect as Virtual Cycling and waits for Intervals.icu to sync it                                         | `just trainerday`    |
| [`packages/shokz`](packages/shokz)           | Copies an album to a Shokz OpenSwim in track order                                                                                                            | `just shokz`         |

## Setup

Requirements: macOS, [uv](https://docs.astral.sh/uv/), [just](https://just.systems),
[Claude Code](https://code.claude.com).

1. Install icuvisor and store the intervals.icu API key in the Keychain:

   ```
   curl -fsSL https://icuvisor.app/install.sh | INSTALL_DIR=~/.local/bin sh
   icuvisor setup
   ```

   Re-run the installer to upgrade, then start a new Claude conversation.

2. Create `.env` (gitignored) at the repo root for trainerday:

   ```
   TRAINERDAY_API_KEY=<key>
   INTERVALS_API_KEY=<key>
   ```

3. Install dependencies and the pre-commit hook: `just setup`

The coach expects `coach/plans/plan.md` (gitignored, see `coach/plans/template.md`). Start it with `cd coach && claude`.

## Development

`just` lists recipes. `just check` runs the prek hooks (ruff, ty via `uv check`, prettier, hygiene), `just test` runs
pytest, `just fmt` fixes formatting. CI runs both on every push and PR; Dependabot opens weekly grouped updates.
