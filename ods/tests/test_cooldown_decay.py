import pytest
import datetime
from ods.engine.session_snapshot import SessionSnapshot
from ods.engine.cooldown import evaluate_cooldown

def test_cooldown_decay():
    snapshot = SessionSnapshot(
        instrument_token=123,
        tradingsymbol="TEST",
        option_type="CE",
        strike=100.0,
        lot_size=10
    )

    start_time = datetime.datetime(2023, 1, 1, 10, 0, 0)

    snapshot.last_disparity_timestamp = start_time
    snapshot.status = "CE ABSORPTION / FRESH POSITIONING"
    snapshot.peak_disparity_status = "CE ABSORPTION / FRESH POSITIONING"

    check_time_4m = start_time + datetime.timedelta(minutes=4)
    evaluate_cooldown(snapshot, check_time_4m, cooldown_minutes=5.0)
    assert snapshot.status == "CE ABSORPTION / FRESH POSITIONING"

    check_time_6m = start_time + datetime.timedelta(minutes=6)
    evaluate_cooldown(snapshot, check_time_6m, cooldown_minutes=5.0)

    assert snapshot.status == "BALANCED"
    assert snapshot.peak_disparity_status == "BALANCED"
    assert snapshot.oi_retention_status == "PENDING"
    assert snapshot.last_disparity_timestamp == datetime.datetime.min
