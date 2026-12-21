import logging
import os
import tempfile
from datetime import datetime
from pathlib import Path

from trainerday.api import download_trainerday_fit, get_latest_trainerday_activity
from trainerday.garmin import garmin_login, modify_fit
from trainerday.intervals import poll_intervals_icu_sync

log = logging.getLogger(__name__)


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="[%(asctime)s %(levelname)-7s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        # force, because fit_tool calls basicConfig on import, which would no-op this
        force=True,
    )
    # fail before the run touches Garmin if an API key is missing
    keys = ("TRAINERDAY_API_KEY", "INTERVALS_ICU_API_KEY")
    if missing := [k for k in keys if not os.environ.get(k)]:
        raise RuntimeError(
            f"Not set: {', '.join(missing)}. Add to tri/.env and run `just trainerday`"
        )

    garmin_client = garmin_login()

    trainerday_activity = get_latest_trainerday_activity()
    fit_bytes = download_trainerday_fit(activity_id=trainerday_activity["id"])

    patched_fit_bytes = modify_fit(
        fit_bytes=fit_bytes, name=trainerday_activity["name"]
    )
    with tempfile.TemporaryDirectory() as temp_dir:
        fit_file = Path(temp_dir) / "activity.fit"
        fit_file.write_bytes(patched_fit_bytes)
        garmin_client.import_activity(str(fit_file))
    log.info(f"Uploaded to Garmin: {trainerday_activity['name']}")
    poll_intervals_icu_sync(
        start=datetime.fromisoformat(trainerday_activity["startDateUTC"])
    )
