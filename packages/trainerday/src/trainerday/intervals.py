import logging
import os
import time
from datetime import datetime, timedelta

import requests

INTERVALS_API = "https://intervals.icu/api/v1"
POLL_TIMEOUT = 60
POLL_INTERVAL = 1
START_TOLERANCE = timedelta(seconds=60)

log = logging.getLogger(__name__)


def poll_intervals_icu_sync(start: datetime) -> None:
    """Wait for an activity starting at `start` (aware) to appear on Intervals.icu."""
    # oldest/newest filter on start_date_local, which is in this machine's timezone
    local_start = start.astimezone().replace(tzinfo=None)
    deadline = time.monotonic() + POLL_TIMEOUT
    while True:
        response = requests.get(
            f"{INTERVALS_API}/athlete/0/activities",
            params={
                "oldest": (local_start - START_TOLERANCE).isoformat(timespec="seconds"),
                "newest": (local_start + START_TOLERANCE).isoformat(timespec="seconds"),
                "fields": "id",
            },
            auth=("API_KEY", os.environ["INTERVALS_ICU_API_KEY"]),
            timeout=30,
        )
        response.raise_for_status()
        if activities := response.json():
            log.info(f"Synced to Intervals.icu: {activities[0]['id']}")
            return

        if time.monotonic() >= deadline:
            log.warning(
                f"Waited {POLL_TIMEOUT}s but Intervals.icu has not synced yet; giving up."
            )
            return
        time.sleep(POLL_INTERVAL)
