"""Train and evaluate a 4-week-ahead price forecast.

Compares LightGBM against a naive baseline ("price stays the same").
Uses a TIME-BASED split: train on older weeks, test on the most recent
weeks, so the model never sees the future during training.

Usage:
    python -m src.models.train_forecast
"""
from __future__ import annotations

import joblib
import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error

from src.features.build_features import HORIZON
from src.utils.config import PROJECT_ROOT, project_path

TEST_WEEKS = 12
DROP = ["week_start", "item_name", "unit", "target_price", "avg_price", "n_obs"]


def mape(y_true, y_pred) -> float:
    y_true, y_pred = np.asarray(y_true), np.asarray(y_pred)
    return float(np.mean(np.abs((y_true - y_pred) / y_true)) * 100)


def split(df: pd.DataFrame):
    df = df.dropna(subset=["target_price", "price_lag_12"])
    cutoff = df["week_start"].max() - pd.Timedelta(weeks=TEST_WEEKS)
    # Leave a HORIZON-week gap so training targets don't overlap the test period
    train = df[df["week_start"] <= cutoff - pd.Timedelta(weeks=HORIZON)]
    test = df[df["week_start"] > cutoff]
    return train, test


def main() -> dict:
    df = pd.read_parquet(project_path("processed") / "model_table.parquet")
    train, test = split(df)
    features = [c for c in df.columns if c not in DROP]
    print(f"  train rows {len(train):,} | test rows {len(test):,} | features {len(features)}")

    # Baseline: assume the price in 4 weeks equals today's price
    baseline = test["median_price"]

    model = lgb.LGBMRegressor(
        n_estimators=600, learning_rate=0.03, num_leaves=31,
        subsample=0.8, subsample_freq=1, colsample_bytree=0.8, random_state=42,
    )
    model.fit(train[features], train["target_price"])
    pred = model.predict(test[features])

    results = {
        "baseline_MAE": mean_absolute_error(test["target_price"], baseline),
        "baseline_MAPE": mape(test["target_price"], baseline),
        "lightgbm_MAE": mean_absolute_error(test["target_price"], pred),
        "lightgbm_MAPE": mape(test["target_price"], pred),
    }
    for k, v in results.items():
        print(f"  {k:15s} {v:.3f}")

    out = PROJECT_ROOT / "models" / "lgbm_price_forecast.joblib"
    joblib.dump({"model": model, "features": features}, out)
    test.assign(pred_price=pred).to_parquet(project_path("processed") / "forecast_test.parquet", index=False)
    print(f"  saved {out.name} and forecast_test.parquet")
    return results


if __name__ == "__main__":
    main()
