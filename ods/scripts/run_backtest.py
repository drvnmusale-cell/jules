import sys
import os
import argparse
import logging
import datetime

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))

from ods.auth.kite_session import get_kite_session
from ods.alerts.notifier import Notifier
from ods.scanner.backtest_scanner import BacktestScanner

logging.basicConfig(level=logging.INFO)

def main():
    parser = argparse.ArgumentParser(description="Run ODS Backtest")
    parser.add_argument("--date", type=str, required=True, help="Date in YYYY-MM-DD format")
    parser.add_argument("--symbol", type=str, required=True, help="Trading symbol (e.g., PFC)")
    parser.add_argument("--opt-token", type=int, default=123456, help="Instrument token for the option")
    parser.add_argument("--spot-token", type=int, default=789012, help="Instrument token for the spot")
    parser.add_argument("--strike", type=float, default=420.0, help="Strike price")
    parser.add_argument("--opt-type", type=str, default="PE", choices=["CE", "PE"], help="Option type")
    parser.add_argument("--lot-size", type=int, default=1, help="Lot size")
    parser.add_argument("--dump-snapshot-state", type=str, default="", help="Dump literal history array for <symbol>@<YYYY-MM-DD HH:MM:SS>")

    args = parser.parse_args()

    try:
        kite = get_kite_session()
        notifier = Notifier()
        scanner = BacktestScanner(kite, notifier)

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

        scanner.run_backtest(
            symbol=args.symbol,
            date_str=args.date,
            contract_token=args.opt_token,
            spot_token=args.spot_token,
            strike=args.strike,
            option_type=args.opt_type,
            lot_size=args.lot_size
        )

    except Exception as e:
        logging.error(f"Failed to run backtest: {e}")

if __name__ == "__main__":
    main()
