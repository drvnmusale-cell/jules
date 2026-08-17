import statistics
import logging
from typing import List, Optional

logger = logging.getLogger(__name__)

def rolling_zscore(current_value: float, history: List[float],
                    min_obs: int = 20, min_std_floor: float = 1e-6) -> Optional[float]:
    n = len(history)
    if n < min_obs:
        return None

    mean = sum(history) / n
    var = sum((x - mean) ** 2 for x in history) / n
    std = var ** 0.5

    if std < min_std_floor:
        logger.warning(f"Raw standard deviation {std} is below floor {min_std_floor}. Using floor value.")
        std_to_use = min_std_floor
    else:
        std_to_use = std

    z = (current_value - mean) / std_to_use
    return z
