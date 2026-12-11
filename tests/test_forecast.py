import numpy as np
import pandas as pd

from src.models.train_forecast import log_change, select_features


def test_raw_price_levels_are_not_features():
    columns = pd.Index(
        [
            "week_start",
            "median_price",
            "price_lag_1",
            "price_roll_mean_4",
            "change_1w",
            "weeks_since_change",
            "target_price",
            "item_name",
        ]
    )
    assert select_features(columns) == ["median_price", "change_1w", "weeks_since_change"]


def test_log_change_round_trips_to_price():
    current = pd.Series([10.0, 4.0])
    future = pd.Series([11.0, 3.0])
    recovered = current * np.exp(log_change(future, current))
    np.testing.assert_allclose(recovered, future)
