import logging

logger = logging.getLogger(__name__)

def passes_coi_filter(ce_oi_shares: int, pe_oi_shares: int, lot_size: int, min_coi_lots: int = 200) -> bool:
    if lot_size <= 0:
        return False

    ce_oi_lots = ce_oi_shares / lot_size
    pe_oi_lots = pe_oi_shares / lot_size

    return (ce_oi_lots + pe_oi_lots) > min_coi_lots
