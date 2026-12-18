# tri

## Developing this repo

Only when asked to change the repo's code (not for coaching questions):

- uv workspace; tools live in `packages/<name>`, each with its own CLAUDE.md. The coach (persona, icuvisor MCP,
  `analyze-day` skill) lives in `coach/` and is started there.
- Commands (just, from the repo root): `just check` (prek: ruff, ty via `uv check`, prettier, hygiene), `just test`
  (pytest), `just fmt`.
- Never run `just trainerday` to test: it uploads to the real Garmin account.
- PRs are squash-merged into main; CI runs `just check` and `just test`.
