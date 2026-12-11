import numpy as np
import pandas as pd

from src.models.detect_anomalies import Z_THRESHOLD, add_change_features, robust_zscore


def test_robust_zscore_flags_a_single_spike():
    changes = pd.Series([0.01, -0.01, 0.0, 0.02, -0.02, 0.01, 0.40, 0.0])
    z = robust_zscore(changes)
    assert z.abs().idxmax() == 6
    assert abs(z[6]) > Z_THRESHOLD
    assert (z.drop(6).abs() < Z_THRESHOLD).all()


def test_small_moves_in_sticky_prices_are_not_extreme():
    # Mostly unchanged weeks give a MAD near zero; without the floor a
    # 2% change would score far above the threshold.
    changes = pd.Series([0.0] * 20 + [0.001, -0.001, 0.02])
    assert abs(robust_zscore(changes).iloc[-1]) < Z_THRESHOLD


def test_robust_zscore_handles_flat_series():
    z = robust_zscore(pd.Series([0.0] * 10))
    assert (z == 0).all()


def test_change_features_are_computed_per_series():
    weeks = pd.date_range("2026-01-05", periods=12, freq="W-MON")
    df = pd.concat(
        [
            pd.DataFrame(
                {
                    "week_start": weeks,
                    "item_code": 1,
                    "state": "Johor",
                    "median_price": np.full(12, 10.0),
                }
            ),
            pd.DataFrame(
                {
                    "week_start": weeks,
                    "item_code": 1,
                    "state": "Perak",
                    "median_price": np.full(12, 20.0),
                }
            ),
        ],
        ignore_index=True,
    )
    out = add_change_features(df)
    # Flat prices in both states: a cross-series leak would show up as a
    # non-zero change where the states meet.
    assert (out["pct_change_1w"] == 0).all()
