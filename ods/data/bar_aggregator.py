import datetime
from dataclasses import dataclass

@dataclass
class Bar:
    timestamp: datetime.datetime
    open: float
    high: float
    low: float
    close: float
    volume: int
    oi: int
    is_historical: bool = False

def build_1m_bar(ticks_or_historical_row, prev_day_volume: int = 0) -> Bar:
    """
    Normalizes EITHER a list of raw ticks for one minute (live mode)
    OR a single historical_data() row (historical mode) into the same
    Bar dataclass: timestamp, open, high, low, close, volume, oi.
    """
    if isinstance(ticks_or_historical_row, dict) and 'date' in ticks_or_historical_row:
        # historical mode: single dict from kite.historical_data()
        row = ticks_or_historical_row
        return Bar(
            timestamp=row['date'],
            open=float(row['open']),
            high=float(row['high']),
            low=float(row['low']),
            close=float(row['close']),
            volume=int(row['volume']),
            oi=int(row.get('oi', 0)),
            is_historical=True
        )
    elif isinstance(ticks_or_historical_row, list) and len(ticks_or_historical_row) > 0:
        # live mode: list of tick dictionaries from WebSocket for a specific minute
        ticks = ticks_or_historical_row
        first_tick = ticks[0]
        last_tick = ticks[-1]

        # We assume the caller handles grouping by minute
        ts = last_tick.get('timestamp') or datetime.datetime.now()

        # Open is first tick's LTP, Close is last tick's LTP
        open_price = float(first_tick['last_price'])
        close_price = float(last_tick['last_price'])

        high_price = max(float(t['last_price']) for t in ticks)
        low_price = min(float(t['last_price']) for t in ticks)

        # Volume accumulated during this minute (fixes live bug to include volume since previous minute)
        end_vol = int(last_tick.get('volume_traded', 0))
        volume = max(0, end_vol - prev_day_volume)

        # OI is typically the last known OI in the minute
        oi = int(last_tick.get('oi', 0))

        return Bar(
            timestamp=ts,
            open=open_price,
            high=high_price,
            low=low_price,
            close=close_price,
            volume=volume,
            oi=oi,
            is_historical=False
        )
    else:
        raise ValueError("Invalid input to build_1m_bar. Expected dict or non-empty list.")
