import sys
import os
import time
import argparse
import datetime
import logging

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from ods.auth.kite_session import get_kite_session
from ods.alerts.notifier import Notifier
from ods.scanner.live_scanner import LiveScanner

logging.basicConfig(level=logging.INFO)

def main():
    parser = argparse.ArgumentParser(description="Run ODS Live Scanner")
    parser.add_argument("--dump-snapshot-state", type=str, default="", help="Dump literal history array for <symbol>@<YYYY-MM-DD HH:MM:SS>")

    args = parser.parse_args()

    try:
        kite = get_kite_session()
        notifier = Notifier()
        scanner = LiveScanner(kite, notifier)

        dump_symbol = None
        dump_time = None
        if args.dump_snapshot_state:
            try:
                dump_symbol, dt_str = args.dump_snapshot_state.split("@")
                dump_time = datetime.datetime.strptime(dt_str.strip(), "%Y-%m-%d %H:%M:%S")
            except ValueError:
                logging.error("Invalid format for --dump-snapshot-state. Expected <symbol>@<YYYY-MM-DD HH:MM:SS>")
                sys.exit(1)

        def on_bar_processed(snapshot, current_ts):
            if dump_symbol == snapshot.tradingsymbol and current_ts == dump_time:
                print(f"--- DUMPING SNAPSHOT STATE FOR {snapshot.tradingsymbol} @ {current_ts} ---")
                print(f"history_1m_volumes: {snapshot.history_1m_volumes}")
                print(f"history_1m_oi_changes: {snapshot.history_1m_oi_changes}")
                print(f"history_1m_spot_volumes: {snapshot.history_1m_spot_volumes}")
                print(f"history_residuals: {snapshot.history_residuals}")
                print(f"last_close: {snapshot.last_close}")
                print(f"last_delta: {snapshot.last_delta}")
                print("-" * 60)

        scanner.on_bar_processed = on_bar_processed

        logging.info("Starting live scanner...")
        scanner.start()

        while True:
            time.sleep(1)

    except KeyboardInterrupt:
        logging.info("Shutting down scanner...")
        scanner.stop()
    except Exception as e:
        logging.error(f"Failed to run live scanner: {e}")

if __name__ == "__main__":
    main()
