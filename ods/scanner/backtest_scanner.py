import logging
import datetime
from typing import Dict, List, Optional
from ..data.historical_client import HistoricalClient
from ..data.bar_aggregator import build_1m_bar, Bar
from ..engine.session_snapshot import SessionSnapshot
from ..engine.event_processor import process_bar
from ..metrics.greeks import implied_volatility, calculate_greeks
from ..alerts.notifier import Notifier

logger = logging.getLogger(__name__)

class BacktestScanner:
    def __init__(self, kite, notifier: Notifier):
        self.kite = kite
        self.historical_client = HistoricalClient(kite)
        self.notifier = notifier
        self.on_bar_processed = None

    def run_backtest(self, symbol: str, date_str: str,
                     contract_token: int, spot_token: int,
                     strike: float, option_type: str, lot_size: int,
                     risk_free_rate: float = 0.07):

        target_date = datetime.datetime.strptime(date_str, "%Y-%m-%d").date()
        from_date = datetime.datetime.combine(target_date, datetime.time(9, 15))
        to_date = datetime.datetime.combine(target_date, datetime.time(15, 30))

        logger.info(f"Fetching historical data for {symbol} on {date_str}...")

        opt_data_raw = self.historical_client.get_historical_data(contract_token, from_date, to_date)
        spot_data_raw = self.historical_client.get_historical_data(spot_token, from_date, to_date)

        if not opt_data_raw or not spot_data_raw:
            logger.error("No historical data returned.")
            return

        spot_map = {row['date']: build_1m_bar(row) for row in spot_data_raw}

        snapshot = SessionSnapshot(
            instrument_token=contract_token,
            tradingsymbol=symbol,
            option_type=option_type,
            strike=strike,
            lot_size=lot_size
        )

        expiry_dt = datetime.datetime.combine(target_date, datetime.time(15, 30))

        logger.info(f"Starting replay of {len(opt_data_raw)} bars...")

        for raw_row in opt_data_raw:
            opt_bar = build_1m_bar(raw_row)
            ts = opt_bar.timestamp

            if ts not in spot_map:
                logger.warning(f"Missing spot data for {ts}, skipping bar.")
                continue

            spot_bar = spot_map[ts]

            time_to_expiry_td = expiry_dt - ts
            T = max(time_to_expiry_td.total_seconds() / (365.25 * 24 * 3600), 1e-6)

            iv = implied_volatility(
                price=opt_bar.close,
                S=spot_bar.close,
                K=strike,
                T=T,
                r=risk_free_rate,
                option_type=option_type
            )

            greeks = calculate_greeks(
                S=spot_bar.close,
                K=strike,
                T=T,
                r=risk_free_rate,
                sigma=iv,
                option_type=option_type
            )

            res = process_bar(snapshot, opt_bar, spot_bar, greeks['delta'])

            for event in res.get('events', []):
                self.notifier.notify(symbol, event)

            if self.on_bar_processed:
                self.on_bar_processed(snapshot, ts)

        logger.info("Backtest completed.")
