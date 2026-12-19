import logging
import os
import tempfile
from pathlib import Path

from trainerday.api import download_trainerday_fit, get_latest_trainerday_activity
from trainerday.garmin import garmin_login, modify_fit

log = logging.getLogger(__name__)


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="[%(asctime)s %(levelname)-7s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        # force, because fit_tool calls basicConfig on import, which would no-op this
        force=True,
    )
    # fail before the run touches Garmin if the API key is missing
    if not os.environ.get("TRAINERDAY_API_KEY"):
        raise RuntimeError(
            "Not set: TRAINERDAY_API_KEY. Add to tri/.env and run `just trainerday`"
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
