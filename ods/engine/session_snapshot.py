import datetime
from dataclasses import dataclass, field
from typing import List

@dataclass
class SessionSnapshot:
    instrument_token: int
    tradingsymbol: str
    option_type: str
    strike: float
    lot_size: int

    history_1m_volumes: List[float] = field(default_factory=list)
    history_1m_oi_changes: List[float] = field(default_factory=list)
    history_1m_spot_volumes: List[float] = field(default_factory=list)
    history_residuals: List[float] = field(default_factory=list)

    last_delta: float = 0.0
    last_close: float = 0.0
    last_oi: int = 0
    last_spot_close: float = 0.0

    last_disparity_timestamp: datetime.datetime = field(default_factory=lambda: datetime.datetime.min)
    status: str = "BALANCED"
    peak_disparity_status: str = "BALANCED"
    oi_retention_status: str = "PENDING"
    retention_evaluated: bool = False

    oi_at_shock_time: int = 0
    has_baseline: bool = False
