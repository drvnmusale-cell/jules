import datetime
from .session_snapshot import SessionSnapshot

def evaluate_cooldown(snapshot: SessionSnapshot, current_time: datetime.datetime, cooldown_minutes: float):
    if snapshot.last_disparity_timestamp == datetime.datetime.min:
        return

    elapsed_mins = (current_time - snapshot.last_disparity_timestamp).total_seconds() / 60.0

    if elapsed_mins > cooldown_minutes:
        snapshot.status = "BALANCED"
        snapshot.peak_disparity_status = "BALANCED"
        snapshot.oi_retention_status = "PENDING"
        snapshot.retention_evaluated = False
        snapshot.last_disparity_timestamp = datetime.datetime.min
