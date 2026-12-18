Uploads the latest TrainerDay ride to Garmin Connect as Virtual Cycling (separates indoor/outdoor totals on
Intervals.icu), then waits for Intervals.icu to sync it. Intervals.icu inherits name and type from Garmin, so never edit
it there.

- Never run `just trainerday` / `uv run trainerday` to test: it uploads to the real Garmin account. Tests mock every
  API; run `just test`.
- Keys come from the environment (`TRAINERDAY_API_KEY`, `INTERVALS_API_KEY`), loaded from `tri/.env` by just. For ad-hoc
  calls use `uv run --env-file .env ...` from the repo root. Never print key values; only send GET requests.
- API refs:
  - Intervals.icu https://intervals.icu/api/v1/docs (OpenAPI)
  - TrainerDay https://api.trainerday.com/ (HTML only)
  - Garmin has no public API (read `garminconnect` source in `.venv`)
