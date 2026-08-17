import pytest
import statistics
from ods.metrics.rolling_stats import rolling_zscore

def test_rolling_zscore_not_enough_data():
    history = [10.0, 12.0, 11.0]
    assert rolling_zscore(15.0, history, min_obs=20) is None

def test_rolling_zscore_computation():
    history = [10.0] * 20

    z = rolling_zscore(12.0, history, min_obs=20, min_std_floor=1e-6)
    assert pytest.approx(z, 0.1) == 2000000.0

def test_rolling_zscore_normal():
    history = list(range(20))

    mean = sum(history) / len(history)
    var = sum((x - mean) ** 2 for x in history) / len(history)
    std = var ** 0.5

    current_val = 20.0
    expected_z = (current_val - mean) / std

    z = rolling_zscore(current_val, history, min_obs=20)
    assert pytest.approx(z, 0.001) == expected_z
