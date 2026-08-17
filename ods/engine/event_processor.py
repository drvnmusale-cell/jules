import datetime
from .session_snapshot import SessionSnapshot
from .cooldown import evaluate_cooldown
from ..metrics.rolling_stats import rolling_zscore
from ..metrics.delta_residual import calculate_delta_residual
from ..config import (
    ROLLING_WINDOW_SIZE, MIN_BASELINE_OBSERVATIONS,
    PRICE_RESIDUAL_Z_MIN, ABSORPTION_VOL_Z_MIN, ABSORPTION_OI_Z_MIN,
    ABSORPTION_OPT_MOVE_Z_MAX, ABSORPTION_VOL_MIN, ABSORPTION_OI_MIN,
    VOL_LOT_MULTIPLIER, OI_LOT_MULTIPLIER, DISPARITY_COOLDOWN_MINUTES,
    RETENTION_CONFIRM_PCT
)
from ..data.bar_aggregator import Bar

def get_quadrant_label(price_change: float, oi_change: float) -> str:
    if price_change > 0 and oi_change > 0: return "LONG BUILDUP"
    elif price_change < 0 and oi_change > 0: return "SHORT BUILDUP"
    elif price_change > 0 and oi_change < 0: return "SHORT COVERING"
    elif price_change < 0 and oi_change < 0: return "LONG UNWINDING"
    else: return "FLAT"

def process_bar(snapshot: SessionSnapshot, opt_bar: Bar, spot_bar: Bar,
                current_delta: float) -> dict:
    evaluate_cooldown(snapshot, opt_bar.timestamp, DISPARITY_COOLDOWN_MINUTES)

    events = []

    price_change = opt_bar.close - snapshot.last_close if snapshot.last_close != 0 else 0
    spot_change = spot_bar.close - snapshot.last_spot_close if snapshot.last_spot_close != 0 else 0
    oi_change = opt_bar.oi - snapshot.last_oi if snapshot.last_oi != 0 else 0

    quadrant_label = get_quadrant_label(price_change, oi_change)

    expected_premium_change = snapshot.last_delta * spot_change
    residual = actual_premium_change = price_change
    if snapshot.last_delta != 0 and snapshot.last_spot_close != 0:
        residual = calculate_delta_residual(snapshot.last_delta, spot_change, actual_premium_change)
    else:
        residual = 0.0

    vol_z = rolling_zscore(opt_bar.volume, snapshot.history_1m_volumes, min_obs=MIN_BASELINE_OBSERVATIONS)
    oi_z = rolling_zscore(oi_change, snapshot.history_1m_oi_changes, min_obs=MIN_BASELINE_OBSERVATIONS)
    spot_vol_z = rolling_zscore(spot_bar.volume, snapshot.history_1m_spot_volumes, min_obs=MIN_BASELINE_OBSERVATIONS)
    residual_z = rolling_zscore(residual, snapshot.history_residuals, min_obs=MIN_BASELINE_OBSERVATIONS)

    snapshot.has_baseline = (
        len(snapshot.history_1m_volumes) >= MIN_BASELINE_OBSERVATIONS and
        len(snapshot.history_1m_oi_changes) >= MIN_BASELINE_OBSERVATIONS and
        len(snapshot.history_1m_spot_volumes) >= MIN_BASELINE_OBSERVATIONS and
        len(snapshot.history_residuals) >= MIN_BASELINE_OBSERVATIONS
    )

    vol_min_floor = min(ABSORPTION_VOL_MIN, VOL_LOT_MULTIPLIER * snapshot.lot_size)
    oi_min_floor = min(ABSORPTION_OI_MIN, OI_LOT_MULTIPLIER * snapshot.lot_size)

    option_rvol = 1.0
    if len(snapshot.history_1m_volumes) >= MIN_BASELINE_OBSERVATIONS:
        mean_vol = sum(snapshot.history_1m_volumes) / len(snapshot.history_1m_volumes)
        if mean_vol > 0:
            option_rvol = opt_bar.volume / mean_vol

    if snapshot.has_baseline:
        vol_shock = opt_bar.volume >= vol_min_floor and vol_z is not None and vol_z >= ABSORPTION_VOL_Z_MIN
        oi_shock = oi_change >= oi_min_floor and oi_z is not None and oi_z >= ABSORPTION_OI_Z_MIN
        flat_move = residual_z is not None and abs(residual_z) <= ABSORPTION_OPT_MOVE_Z_MAX

        is_absorption = vol_shock and oi_shock and flat_move

        is_ce = snapshot.option_type == 'CE'
        is_pe = snapshot.option_type == 'PE'

        is_ce_buy_disparity = is_ce and (oi_change > 0) and (residual_z is not None and residual_z >= PRICE_RESIDUAL_Z_MIN) and (option_rvol >= 1.5 or (vol_z is not None and vol_z >= 2.0))
        is_pe_buy_disparity = is_pe and (oi_change > 0) and (residual_z is not None and residual_z <= -PRICE_RESIDUAL_Z_MIN) and (option_rvol >= 1.5 or (vol_z is not None and vol_z >= 2.0))

        trigger_happened = False
        new_status = snapshot.status

        if is_absorption:
            trigger_happened = True
            new_status = f"{snapshot.option_type} ABSORPTION / FRESH POSITIONING"
        elif is_ce_buy_disparity or is_pe_buy_disparity:
            trigger_happened = True
            new_status = f"{snapshot.option_type} BUY DISPARITY"

        if trigger_happened:
            snapshot.last_disparity_timestamp = opt_bar.timestamp
            snapshot.status = new_status
            snapshot.peak_disparity_status = new_status
            snapshot.oi_at_shock_time = opt_bar.oi
            snapshot.retention_evaluated = False
            snapshot.oi_retention_status = "PENDING"
            events.append({
                "type": "DISPARITY_TRIGGER",
                "status": new_status,
                "timestamp": opt_bar.timestamp,
                "quadrant": quadrant_label
            })

        if snapshot.peak_disparity_status != "BALANCED":
            elapsed_mins = (opt_bar.timestamp - snapshot.last_disparity_timestamp).total_seconds() / 60.0
            if elapsed_mins >= 5.0 and not snapshot.retention_evaluated:
                if snapshot.oi_at_shock_time > 0:
                    retention_pct = opt_bar.oi / snapshot.oi_at_shock_time
                    if retention_pct >= RETENTION_CONFIRM_PCT:
                        snapshot.status = "HIGH-CONVICTION CONFIRMED"
                        snapshot.oi_retention_status = f"RETAINED ({retention_pct*100:.1f}%)"
                        events.append({
                            "type": "RETENTION_CONFIRMED",
                            "status": snapshot.status,
                            "retention": snapshot.oi_retention_status,
                            "timestamp": opt_bar.timestamp
                        })
                    else:
                        snapshot.status = "FAILED RETENTION"
                        snapshot.oi_retention_status = f"LOST ({retention_pct*100:.1f}%)"
                snapshot.retention_evaluated = True

    snapshot.last_close = opt_bar.close
    snapshot.last_spot_close = spot_bar.close
    snapshot.last_oi = opt_bar.oi
    snapshot.last_delta = current_delta

    snapshot.history_1m_volumes.append(opt_bar.volume)
    snapshot.history_1m_oi_changes.append(oi_change)
    snapshot.history_1m_spot_volumes.append(spot_bar.volume)
    snapshot.history_residuals.append(residual)

    if len(snapshot.history_1m_volumes) > ROLLING_WINDOW_SIZE: snapshot.history_1m_volumes.pop(0)
    if len(snapshot.history_1m_oi_changes) > ROLLING_WINDOW_SIZE: snapshot.history_1m_oi_changes.pop(0)
    if len(snapshot.history_1m_spot_volumes) > ROLLING_WINDOW_SIZE: snapshot.history_1m_spot_volumes.pop(0)
    if len(snapshot.history_residuals) > ROLLING_WINDOW_SIZE: snapshot.history_residuals.pop(0)

    return {
        "timestamp": opt_bar.timestamp,
        "quadrant": quadrant_label,
        "events": events,
        "is_absorption": locals().get("is_absorption", False),
        "status": snapshot.status,
        "oi_retention_status": snapshot.oi_retention_status
    }
