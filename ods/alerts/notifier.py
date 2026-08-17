import logging

logger = logging.getLogger(__name__)

class Notifier:
    def __init__(self):
        pass

    def notify(self, contract_symbol: str, event_data: dict):
        msg = f"ALERT [{event_data.get('timestamp')}]: {contract_symbol} -> {event_data.get('status')}"
        if 'retention' in event_data:
            msg += f" | Retention: {event_data['retention']}"
        if 'quadrant' in event_data:
            msg += f" | Quad: {event_data['quadrant']}"

        logger.warning(msg)
        print(f"\n{'='*40}\n{msg}\n{'='*40}\n")
