import numpy as np
import pandas as pd
import pytest

from src.features.build_features import HORIZON_WEEKS, add_features, attach_fuel


@pytest.fixture
def weekly_prices() -> pd.DataFrame:
    weeks = pd.date_range("2026-01-05", periods=20, freq="W-MON")
    frames = []
    for item_code, state, base in [(1, "Johor", 10.0), (2, "Selangor", 50.0)]:
        frames.append(
            pd.DataFrame(
                {
                    "week_start": weeks,
                    "item_code": item_code,
                    "state": state,
                    "median_price": base + np.arange(len(weeks)),
                }
            )
        )
    return pd.concat(frames, ignore_index=True)


def test_lags_stay_within_each_series(weekly_prices):
    out = add_features(weekly_prices)
    first_rows = out.groupby(["item_code", "state"]).head(1)
    # The first week of a series has no history, even though another
    # series sits directly above it in the frame.
    assert first_rows["price_lag_1"].isna().all()


def test_lag_and_target_line_up_with_time(weekly_prices):
    out = add_features(weekly_prices)
    row = out[(out["item_code"] == 1)].iloc[5]
    assert row["price_lag_1"] == row["median_price"] - 1
    assert row["target_price"] == row["median_price"] + HORIZON_WEEKS


def test_rolling_mean_excludes_current_week(weekly_prices):
    out = add_features(weekly_prices)
    row = out[(out["item_code"] == 1)].iloc[4]
    # weeks 0-3 of the series are 10, 11, 12, 13
    assert row["price_roll_mean_4"] == pytest.approx(11.5)


def test_input_frame_is_not_modified(weekly_prices):
    before = weekly_prices.copy()
    add_features(weekly_prices)
    pd.testing.assert_frame_equal(weekly_prices, before)


def test_fuel_is_carried_forward_without_crossing_series(weekly_prices):
    fuel = pd.DataFrame({"week_start": [pd.Timestamp("2026-01-05")], "fuel_ron95": [1.99]})
    out = attach_fuel(weekly_prices, fuel)
    assert out["fuel_ron95"].eq(1.99).all()


def test_weeks_since_change_counts_unchanged_weeks():
    df = pd.DataFrame(
        {
            "week_start": pd.date_range("2026-01-05", periods=6, freq="W-MON"),
            "item_code": 1,
            "state": "Johor",
            "median_price": [5.0, 5.0, 5.0, 6.0, 6.0, 6.0],
        }
    )
    out = add_features(df)
    assert out["weeks_since_change"].tolist() == [0, 1, 2, 0, 1, 2]


def test_change_features_are_scale_free(weekly_prices):
    out = add_features(weekly_prices)
    row = out[out["item_code"] == 1].iloc[5]
    assert row["change_1w"] == pytest.approx(row["median_price"] / row["price_lag_1"] - 1)
