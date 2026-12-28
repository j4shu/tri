## Development

- uv workspace; tools live in `packages/<name>`.
- Verify with `just check` and `just test`.

## trainerday

- Never run `just trainerday` / `just ride` to test: they upload to the real Garmin account. Tests mock every API.
- API keys come from the root `.env`, loaded by `just`; for ad-hoc calls use `uv run --env-file .env ...`, GET only,
  never print key values.
- APIs:
  - TrainerDay https://api.trainerday.com/ (HTML only)
  - Garmin has no public API, so read the `garminconnect` source in `.venv`
  - Intervals.icu https://intervals.icu/api/v1/docs (OpenAPI)

## shokz

- Never test against a real device or drive a real terminal; tests patch the prompts.
