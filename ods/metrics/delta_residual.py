def calculate_delta_residual(expected_delta: float, spot_change: float, actual_premium_change: float) -> float:
    expected_premium_change = expected_delta * spot_change
    residual = actual_premium_change - expected_premium_change
    return residual
