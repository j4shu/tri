# trainerday

Uploads the latest [TrainerDay](https://trainerday.com/) indoor cycling workout
to [Garmin Connect](https://connect.garmin.com/) and waits for it to sync to
[Intervals.icu](https://intervals.icu/).

## Motivation

TrainerDay can export a `.fit` file of your indoor ride, but it isn't uploaded
to Garmin Connect automatically. Uploading it by hand makes Garmin call it
"Cycling" with type "Cycling", so you then have to change the type to "Virtual
Cycling" (to separate indoor from outdoor totals on Intervals.icu) and rename
it, and Intervals.icu inherits the bad values until you do.

## How it works

1. Logs in to Garmin. The session is cached at `~/.garminconnect`; the first
   run prompts for email, password and MFA code.
2. Fetches your most recent TrainerDay activity and downloads its `.fit` file.
3. Patches the `.fit` file with [`fit-tool`](https://pypi.org/project/fit-tool/):
   sets `sub_sport` to `virtual_activity` and `local_timestamp` to your local
   timezone.
4. Uploads it, waits for Garmin to index it, then renames it after the
   TrainerDay workout.
5. Polls Intervals.icu until the activity syncs from Garmin (it inherits the
   name and type).

## Usage

Put `TRAINERDAY_API_KEY` ([TrainerDay API](https://api.trainerday.com/)) and
`INTERVALS_API_KEY` ([Intervals.icu settings](https://intervals.icu/settings))
in `tri/.env`, then from the repo root:

```
just trainerday
```
