import logging
from typing import Dict, List
from ..config import STRIKE_RANGE

logger = logging.getLogger(__name__)

def select_strikes(spot_price: float, contracts: List[Dict]) -> List[Dict]:
    if not contracts:
        return []

    strikes = sorted(list(set(c['strike'] for c in contracts)))
    if not strikes:
        return []

    atm_strike = min(strikes, key=lambda x: abs(x - spot_price))
    atm_idx = strikes.index(atm_strike)

    start_idx = max(0, atm_idx - STRIKE_RANGE)
    end_idx = min(len(strikes), atm_idx + STRIKE_RANGE + 1)

    selected_strikes = set(strikes[start_idx:end_idx])
    selected_contracts = [c for c in contracts if c['strike'] in selected_strikes]

    return selected_contracts
