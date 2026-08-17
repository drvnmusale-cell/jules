import logging
from kiteconnect import KiteTicker

logger = logging.getLogger(__name__)

class WebsocketClient:
    def __init__(self, api_key: str, access_token: str, on_ticks_callback):
        self.kws = KiteTicker(api_key, access_token)
        self.on_ticks_callback = on_ticks_callback
        self.current_tokens = set()

        self.kws.on_ticks = self._on_ticks
        self.kws.on_connect = self._on_connect
        self.kws.on_close = self._on_close
        self.kws.on_error = self._on_error
        self.kws.on_reconnect = self._on_reconnect

    def _on_ticks(self, ws, ticks):
        if self.on_ticks_callback:
            self.on_ticks_callback(ticks)

    def _on_connect(self, ws, response):
        logger.info("WebSocket connected.")
        if self.current_tokens:
            self._resubscribe()

    def _on_close(self, ws, code, reason):
        logger.warning(f"WebSocket closed: {code} - {reason}")

    def _on_error(self, ws, code, reason):
        logger.error(f"WebSocket error: {code} - {reason}")

    def _on_reconnect(self, ws, attempts_count):
        logger.info(f"WebSocket reconnecting... Attempt {attempts_count}")

    def _resubscribe(self):
        if not self.current_tokens:
            return
        tokens_list = list(self.current_tokens)
        self.kws.subscribe(tokens_list)
        self.kws.set_mode(self.kws.MODE_FULL, tokens_list)
        logger.info(f"Subscribed to {len(tokens_list)} tokens in FULL mode.")

    def update_subscriptions(self, new_tokens_set: set):
        to_unsubscribe = self.current_tokens - new_tokens_set
        to_subscribe = new_tokens_set - self.current_tokens

        if to_unsubscribe:
            unsub_list = list(to_unsubscribe)
            self.kws.unsubscribe(unsub_list)
            logger.info(f"Unsubscribed from {len(unsub_list)} tokens.")

        if to_subscribe:
            sub_list = list(to_subscribe)
            self.kws.subscribe(sub_list)
            self.kws.set_mode(self.kws.MODE_FULL, sub_list)
            logger.info(f"Subscribed to {len(sub_list)} new tokens in FULL mode.")

        self.current_tokens = new_tokens_set

    def start_in_background(self):
        self.kws.connect(threaded=True)

    def stop(self):
        self.kws.close()
