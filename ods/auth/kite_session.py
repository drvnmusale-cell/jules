import os
import logging
from kiteconnect import KiteConnect

logger = logging.getLogger(__name__)

def get_kite_session() -> KiteConnect:
    api_key = os.getenv("KITE_API_KEY")
    access_token = os.getenv("KITE_ACCESS_TOKEN")

    if not api_key or not access_token:
        # Ground Rule 5: Fails loudly if credentials are missing.
        raise ValueError("Missing KITE_API_KEY or KITE_ACCESS_TOKEN in environment.")

    kite = KiteConnect(api_key=api_key)
    kite.set_access_token(access_token)

    return kite
