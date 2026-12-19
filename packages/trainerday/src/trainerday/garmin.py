import getpass
import logging
from datetime import UTC, datetime
from pathlib import Path

from fit_tool import FitFile
from fit_tool.fit_file_builder import FitFileBuilder
from fit_tool.profile.messages.activity_message import ActivityMessage
from fit_tool.profile.messages.session_message import SessionMessage
from fit_tool.profile.messages.training_file_message import TrainingFileMessage
from fit_tool.profile.messages.workout_message import WorkoutMessage
from fit_tool.profile.profile_type import FileType, SubSport
from fit_tool.utils.conversions import to_seconds_since_1989_epoch
from garminconnect import (
    Garmin,
    GarminConnectAuthenticationError,
    GarminConnectConnectionError,
)

TOKENSTORE = Path("~/.garminconnect").expanduser()

log = logging.getLogger(__name__)


def garmin_login() -> Garmin:
    """
    Return an authenticated Garmin client, logging in at the start of a run.
    Reuses the cached session at TOKENSTORE when present and still valid
    (refreshing a near-expiry token); otherwise prompts for credentials (+ MFA)
    and caches a fresh session.
    """
    if TOKENSTORE.exists():
        try:
            client = Garmin()
            # validates + refreshes if near expiry
            client.login(str(TOKENSTORE))
            log.info(f"Found cached Garmin session: {TOKENSTORE}.")
            return client
        except (
            GarminConnectAuthenticationError,
            GarminConnectConnectionError,
        ) as exc:
            log.warning(f"Cached session unusable: ({exc}); logging in fresh.")

    email = input("Garmin Connect email: ").strip()
    password = getpass.getpass("Garmin Connect password: ")
    client = Garmin(
        email,
        password,
        prompt_mfa=lambda: input("MFA/2FA code: ").strip(),
    )
    client.login(str(TOKENSTORE))  # caches tokens to TOKENSTORE
    log.info(f"Successfully logged in. Garmin session cached: {TOKENSTORE}")
    return client


def modify_fit(fit_bytes: bytes, name: str) -> bytes:
    """Set the FIT's sub_sport to virtual_activity, local timezone, and activity name."""
    fit = FitFile.from_bytes(fit_bytes)
    session_index = None
    has_activity = False
    for i, record in enumerate(fit.records):
        match record.message:
            case SessionMessage() as session:
                session.sub_sport = SubSport.VIRTUAL_ACTIVITY
                session_index = i
                log.info("Set sub_sport to virtual_activity.")
            case ActivityMessage() as activity:
                if activity.timestamp is None:
                    raise ValueError("Activity message has no timestamp.")
                utc = datetime.fromtimestamp(activity.timestamp / 1000, tz=UTC)
                local = utc.astimezone()
                offset = local.utcoffset()
                assert offset is not None  # astimezone() is always aware
                # fit_tool exposes timestamp as unix ms, but local_timestamp in the FIT wire format
                activity.local_timestamp = to_seconds_since_1989_epoch(
                    activity.timestamp + int(offset.total_seconds() * 1000)
                )
                has_activity = True
                log.info(f"Set local timezone to {local.tzname()}")
    if session_index is None:
        raise ValueError("No session message found in the .fit file.")
    if not has_activity:
        raise ValueError("No activity message found in the .fit file.")

    # Garmin titles the activity from wkt_name only if a training_file message is present
    # and its Activity Name display preference is "Workout Name (when available)"
    training_file = TrainingFileMessage(local_id=14)
    training_file.type = FileType.WORKOUT
    workout = WorkoutMessage(local_id=15)
    workout.workout_name = name
    builder = FitFileBuilder()
    builder.add_all([training_file, workout])
    fit.records[session_index:session_index] = builder.records
    fit.mark_dirty()
    log.info(f"Set activity name to: {name}")

    return fit.to_bytes()
