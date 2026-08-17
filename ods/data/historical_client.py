import time
import logging
import datetime
from typing import List, Dict, Any

logger = logging.getLogger(__name__)

class HistoricalClient:
    def __init__(self, kite, req_per_sec: int = 3):
        self.kite = kite
        self.req_per_sec = req_per_sec
        self._last_req_time = 0.0

    def _wait_for_rate_limit(self):
        now = time.time()
        elapsed = now - self._last_req_time
        min_interval = 1.0 / self.req_per_sec
        if elapsed < min_interval:
            time.sleep(min_interval - elapsed)
        self._last_req_time = time.time()

    def get_historical_data(self, instrument_token: int, from_date: datetime.datetime, to_date: datetime.datetime, interval="minute") -> List[Dict[str, Any]]:
        self._wait_for_rate_limit()
        try:
            from_str = from_date.strftime("%Y-%m-%d %H:%M:%S")
            to_str = to_date.strftime("%Y-%m-%d %H:%M:%S")

            data = self.kite.historical_data(
                instrument_token=instrument_token,
                from_date=from_str,
                to_date=to_str,
                interval=interval,
                oi=True
            )
            return data
        except Exception as e:
            logger.error(f"Failed to fetch historical data for {instrument_token}: {e}")
            raise
