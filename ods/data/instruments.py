import os
import json
import logging
import datetime
from typing import Dict, List, Any

logger = logging.getLogger(__name__)

INSTRUMENTS_CACHE_FILE = "instruments_cache.json"

class InstrumentMaster:
    def __init__(self, kite):
        self.kite = kite
        self.instruments = []
        self.underlying_to_contracts = {}

    def fetch_and_build(self):
        today = datetime.datetime.now().date()
        cache_valid = False

        if os.path.exists(INSTRUMENTS_CACHE_FILE):
            mtime = datetime.datetime.fromtimestamp(os.path.getmtime(INSTRUMENTS_CACHE_FILE)).date()
            if mtime == today:
                try:
                    with open(INSTRUMENTS_CACHE_FILE, 'r') as f:
                        self.instruments = json.load(f)
                        cache_valid = True
                        logger.info("Loaded instruments from daily cache.")
                except Exception as e:
                    logger.warning(f"Failed to read cache: {e}")

        if not cache_valid:
            logger.info("Fetching NFO instruments from Kite API...")
            try:
                raw_instruments = self.kite.instruments("NFO")
                raw_nse_instruments = self.kite.instruments("NSE") # Get NSE for spots
                self.instruments = []
                for inst in raw_instruments + raw_nse_instruments:
                    inst_dict = dict(inst)
                    if 'expiry' in inst_dict and isinstance(inst_dict['expiry'], datetime.date):
                        inst_dict['expiry'] = inst_dict['expiry'].strftime("%Y-%m-%d")
                    self.instruments.append(inst_dict)

                with open(INSTRUMENTS_CACHE_FILE, 'w') as f:
                    json.dump(self.instruments, f)
            except Exception as e:
                logger.error(f"Failed to fetch instruments: {e}")
                raise

        self._build_lookups()

    def _build_lookups(self):
        opts = [i for i in self.instruments if i.get('segment') == 'NFO-OPT']

        lookup = {}
        for opt in opts:
            name = opt.get('name')
            if not name:
                continue

            expiry = opt.get('expiry')
            if not expiry:
                continue

            if name not in lookup:
                lookup[name] = {}
            if expiry not in lookup[name]:
                lookup[name][expiry] = []

            lookup[name][expiry].append(opt)

        self.underlying_to_contracts = lookup

    def get_nearest_expiry(self, underlying: str) -> str | None:
        if underlying not in self.underlying_to_contracts:
            return None

        expiries = list(self.underlying_to_contracts[underlying].keys())
        try:
            expiries.sort(key=lambda x: datetime.datetime.strptime(x, "%Y-%m-%d").date())
            today = datetime.datetime.now().date()
            for exp in expiries:
                d = datetime.datetime.strptime(exp, "%Y-%m-%d").date()
                if d >= today:
                    return exp
            return expiries[0] if expiries else None
        except Exception:
            expiries.sort()
            return expiries[0] if expiries else None

    def get_contracts_for_underlying(self, underlying: str, expiry: str = None) -> List[Dict]:
        if underlying not in self.underlying_to_contracts:
            return []

        if not expiry:
            expiry = self.get_nearest_expiry(underlying)

        if not expiry or expiry not in self.underlying_to_contracts[underlying]:
            return []

        return self.underlying_to_contracts[underlying][expiry]
