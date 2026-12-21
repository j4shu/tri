# tri

## Development

- uv workspace; tools live in `packages/<name>`. The coach lives in `coach/` and is started there.
- Commands (`just`, from the repo root): `just check`, `just test`, `just fmt`.

### trainerday

- Never run `just trainerday` / `uv run trainerday` to test: it uploads to the real Garmin account. Tests mock every
  API.
- API keys come from the root `.env`, loaded by `just`; for ad-hoc calls use `uv run --env-file .env ...`, GET only,
  never print key values.
- APIs:
  - TrainerDay https://api.trainerday.com/ (HTML only)
  - Garmin has no public API, so read the `garminconnect` source in `.venv`
  - Intervals.icu https://intervals.icu/api/v1/docs (OpenAPI)

### shokz

- macOS only; devices are the volumes in /Volumes except the boot disk.
- Tests patch `pick` and `confirm`; never test against a real device or drive a real terminal.
