import pytest
import datetime
from ods.engine.session_snapshot import SessionSnapshot
from ods.engine.event_processor import process_bar, get_quadrant_label
from ods.data.bar_aggregator import Bar

def test_quadrant_labels():
    assert get_quadrant_label(1.0, 100) == "LONG BUILDUP"
    assert get_quadrant_label(-1.0, 100) == "SHORT BUILDUP"
    assert get_quadrant_label(1.0, -100) == "SHORT COVERING"
    assert get_quadrant_label(-1.0, -100) == "LONG UNWINDING"
    assert get_quadrant_label(0.0, 0) == "FLAT"

def test_retention_confirmation_sync():
    snapshot = SessionSnapshot(
        instrument_token=123,
        tradingsymbol="TEST",
        option_type="CE",
        strike=100.0,
        lot_size=10
    )

    snapshot.history_1m_volumes = [1000] * 20
    snapshot.history_1m_oi_changes = [100] * 20
    snapshot.history_1m_spot_volumes = [1000] * 20
    snapshot.history_residuals = [0.0] * 20
    snapshot.has_baseline = True

    event_time = datetime.datetime(2023, 1, 1, 10, 0, 0)
    snapshot.last_disparity_timestamp = event_time
    snapshot.status = "CE ABSORPTION / FRESH POSITIONING"
    snapshot.peak_disparity_status = "CE ABSORPTION / FRESH POSITIONING"
    snapshot.oi_at_shock_time = 10000

    current_time = datetime.datetime(2023, 1, 1, 10, 5, 0)

    opt_bar = Bar(timestamp=current_time, open=10, high=10, low=10, close=10, volume=100, oi=9500)
    spot_bar = Bar(timestamp=current_time, open=100, high=100, low=100, close=100, volume=100, oi=0)

    res = process_bar(snapshot, opt_bar, spot_bar, current_delta=0.5)

    assert snapshot.retention_evaluated == True
    assert snapshot.status == "HIGH-CONVICTION CONFIRMED"
    assert snapshot.oi_retention_status.startswith("RETAINED")

    assert "CONFIRMED" in res['status']
    assert "RETAINED" in res['oi_retention_status']

def test_retention_failure_sync():
    snapshot = SessionSnapshot(
        instrument_token=123,
        tradingsymbol="TEST",
        option_type="CE",
        strike=100.0,
        lot_size=10
    )

    snapshot.history_1m_volumes = [1000] * 20
    snapshot.history_1m_oi_changes = [100] * 20
    snapshot.history_1m_spot_volumes = [1000] * 20
    snapshot.history_residuals = [0.0] * 20
    snapshot.has_baseline = True

    event_time = datetime.datetime(2023, 1, 1, 10, 0, 0)
    snapshot.last_disparity_timestamp = event_time
    snapshot.status = "CE ABSORPTION / FRESH POSITIONING"
    snapshot.peak_disparity_status = "CE ABSORPTION / FRESH POSITIONING"
    snapshot.oi_at_shock_time = 10000

    current_time = datetime.datetime(2023, 1, 1, 10, 5, 0)

    opt_bar = Bar(timestamp=current_time, open=10, high=10, low=10, close=10, volume=100, oi=8500)
    spot_bar = Bar(timestamp=current_time, open=100, high=100, low=100, close=100, volume=100, oi=0)

    res = process_bar(snapshot, opt_bar, spot_bar, current_delta=0.5)

    assert snapshot.retention_evaluated == True
    assert snapshot.status == "FAILED RETENTION"
    assert snapshot.oi_retention_status.startswith("LOST")
