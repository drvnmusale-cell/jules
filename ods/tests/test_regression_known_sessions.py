import pytest
import datetime
import csv
import os
from ods.engine.session_snapshot import SessionSnapshot
from ods.engine.event_processor import process_bar
from ods.data.bar_aggregator import Bar

FIXTURE_DIR = os.path.join(os.path.dirname(__file__), '..', 'data_fixtures', 'validated_csv')

def load_and_process_csv(filename, snapshot):
    results = []
    filepath = os.path.join(FIXTURE_DIR, filename)
    with open(filepath, 'r') as f:
        reader = csv.DictReader(f)
        for row in reader:
            ts = datetime.datetime.strptime(row['date'], "%Y-%m-%d %H:%M:%S")

            opt_bar = Bar(
                timestamp=ts,
                open=float(row['open']),
                high=float(row['high']),
                low=float(row['low']),
                close=float(row['close']),
                volume=int(row['volume']),
                oi=int(row['oi'])
            )

            spot_bar = Bar(
                timestamp=ts,
                open=float(row['spot_open']),
                high=float(row['spot_high']),
                low=float(row['spot_low']),
                close=float(row['spot_close']),
                volume=int(row['spot_volume']),
                oi=0
            )

            res = process_bar(snapshot, opt_bar, spot_bar, current_delta=0.5)
            if 'is_absorption' in row:
                res['expected_absorption'] = row['is_absorption'] == 'True'
            if 'is_retention' in row:
                res['expected_retention'] = row['is_retention'] == 'True'
            if 'quadrant' in row:
                res['expected_quadrant'] = row['quadrant']

            results.append((ts, res))

    return results

def test_pfc_regression():
    snapshot = SessionSnapshot(
        instrument_token=1, tradingsymbol="PFC", option_type="PE", strike=420.0, lot_size=2000
    )

    results = load_and_process_csv('PFC.csv', snapshot)

    for ts, res in results:
        if ts.time() == datetime.time(12, 16):
            assert res['is_absorption'] == True
            assert res['status'] == "PE ABSORPTION / FRESH POSITIONING"
        elif ts.time() == datetime.time(12, 21):
            assert res['status'] == "HIGH-CONVICTION CONFIRMED"
            assert "RETAINED" in res['oi_retention_status']

def test_nationalum_regression():
    snapshot = SessionSnapshot(
        instrument_token=2, tradingsymbol="NATIONALUM", option_type="CE", strike=390.0, lot_size=1500
    )

    results = load_and_process_csv('NATIONALUM.csv', snapshot)

    for ts, res in results:
        if ts.time() == datetime.time(9, 27):
            assert res['is_absorption'] == False
        elif ts.time() == datetime.time(9, 52):
            assert res['quadrant'] == "SHORT COVERING"

def test_shriramfin_regression():
    snapshot = SessionSnapshot(
        instrument_token=3, tradingsymbol="SHRIRAMFIN", option_type="CE", strike=1120.0, lot_size=1000
    )

    results = load_and_process_csv('SHRIRAMFIN.csv', snapshot)

    for ts, res in results:
        if ts.time() == datetime.time(10, 22):
            assert res['quadrant'] == "LONG BUILDUP"
