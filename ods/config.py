import os

# --- Stage 1 Gate ---
COI_MIN_LOTS = int(os.getenv("COI_MIN_LOTS", "200"))

# --- Universe Scope ---
STRIKE_RANGE = int(os.getenv("STRIKE_RANGE", "5"))

# --- Rolling Statistics ---
ROLLING_WINDOW_SIZE = int(os.getenv("ROLLING_WINDOW_SIZE", "30"))
MIN_BASELINE_OBSERVATIONS = int(os.getenv("MIN_BASELINE_OBSERVATIONS", "20"))

# --- Detection Thresholds ---
PRICE_RESIDUAL_Z_MIN = float(os.getenv("PRICE_RESIDUAL_Z_MIN", "2.0"))

# Absorption detector thresholds (PFC 12:16 pattern)
ABSORPTION_VOL_Z_MIN = float(os.getenv("ABSORPTION_VOL_Z_MIN", "3.0"))
ABSORPTION_OI_Z_MIN = float(os.getenv("ABSORPTION_OI_Z_MIN", "2.5"))
ABSORPTION_OPT_MOVE_Z_MAX = float(os.getenv("ABSORPTION_OPT_MOVE_Z_MAX", "0.75"))

# Fixed ceiling minimums for absorption
ABSORPTION_VOL_MIN = int(os.getenv("ABSORPTION_VOL_MIN", "10000"))
ABSORPTION_OI_MIN = int(os.getenv("ABSORPTION_OI_MIN", "50000"))

# Lot-scaled floor multipliers
VOL_LOT_MULTIPLIER = int(os.getenv("VOL_LOT_MULTIPLIER", "20"))
OI_LOT_MULTIPLIER = int(os.getenv("OI_LOT_MULTIPLIER", "100"))

# --- Cooldown & State ---
DISPARITY_COOLDOWN_MINUTES = float(os.getenv("DISPARITY_COOLDOWN_MINUTES", "5.0"))
RETENTION_CONFIRM_PCT = float(os.getenv("RETENTION_CONFIRM_PCT", "0.90"))
