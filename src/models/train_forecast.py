"""Train and evaluate the 4-week-ahead price forecast.

    python -m src.models.train_forecast

LightGBM is compared against a naive baseline that assumes the price
stays where it is. That baseline is hard to beat for sticky grocery
prices, so the model predicts the log change over the horizon from
scale-free features, rather than the raw price.

The split is by time: train on older weeks, test on the most recent ones,
with a gap so training targets can't overlap the test period.
"""

import logging

import joblib
import lightgbm as lgb
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error

from src.features.build_features import HORIZON_WEEKS, LAG_WEEKS
from src.utils.config import PROJECT_ROOT, project_path
from src.utils.log import configure_logging

log = logging.getLogger(__name__)

TEST_WEEKS = 12
TARGET = "target_price"
NON_FEATURES = {"week_start", "item_name", "unit", "avg_price", "n_obs", TARGET}
# Raw price levels (lags, rolling stats) only teach the model that expensive
# items stay expensive; their scale-free versions are used instead.
LEVEL_PREFIX = "price_"
MODEL_FILE = PROJECT_ROOT / "models" / "lgbm_price_forecast.joblib"

LGBM_PARAMS = {
    # L1 loss targets the median change. Most weeks the median change is zero,
    # so the model only predicts a move when the features clearly point to one,
    # and it is scored on MAE, the same loss it is trained on.
    "objective": "l1",
    "n_estimators": 600,
    "learning_rate": 0.03,
    "num_leaves": 31,
    "subsample": 0.8,
    "subsample_freq": 1,
    "colsample_bytree": 0.8,
    "min_child_samples": 50,
    "reg_lambda": 1.0,
    "random_state": 42,
    "verbose": -1,
}


def mape(y_true: pd.Series, y_pred: np.ndarray) -> float:
    y_true = np.asarray(y_true, dtype=float)
    return float(np.mean(np.abs((y_true - y_pred) / y_true)) * 100)


def time_split(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    # Drop the warm-up weeks where the longest lag is still empty.
    df = df.dropna(subset=[TARGET, f"price_lag_{max(LAG_WEEKS)}"])
    cutoff = df["week_start"].max() - pd.Timedelta(weeks=TEST_WEEKS)
    gap = pd.Timedelta(weeks=HORIZON_WEEKS)

    train = df[df["week_start"] <= cutoff - gap]
    test = df[df["week_start"] > cutoff]
    return train, test


def select_features(columns: pd.Index) -> list[str]:
    return [c for c in columns if c not in NON_FEATURES and not c.startswith(LEVEL_PREFIX)]


def log_change(future: pd.Series, current: pd.Series) -> pd.Series:
    return np.log(future / current)


def evaluate(y_true: pd.Series, y_pred: np.ndarray) -> dict[str, float]:
    return {"MAE": mean_absolute_error(y_true, y_pred), "MAPE": mape(y_true, y_pred)}


def main() -> dict[str, dict[str, float]]:
    df = pd.read_parquet(project_path("processed") / "model_table.parquet")
    train, test = time_split(df)
    features = select_features(df.columns)
    log.info("train %d rows, test %d rows, %d features", len(train), len(test), len(features))

    model = lgb.LGBMRegressor(**LGBM_PARAMS)
    model.fit(train[features], log_change(train[TARGET], train["median_price"]))
    predictions = test["median_price"].to_numpy() * np.exp(model.predict(test[features]))

    changed = (test[TARGET] != test["median_price"]).to_numpy()
    log.info("price changed over the horizon in %.0f%% of test rows", 100 * changed.mean())

    results = {
        "baseline": evaluate(test[TARGET], test["median_price"].to_numpy()),
        "lightgbm": evaluate(test[TARGET], predictions),
        # Where the price actually moved is where a forecast earns its keep.
        "baseline (price moved)": evaluate(
            test.loc[changed, TARGET], test.loc[changed, "median_price"].to_numpy()
        ),
        "lightgbm (price moved)": evaluate(test.loc[changed, TARGET], predictions[changed]),
    }
    for name, scores in results.items():
        log.info("%-24s MAE %.3f  MAPE %.2f%%", name, scores["MAE"], scores["MAPE"])

    joblib.dump({"model": model, "features": features}, MODEL_FILE)
    test.assign(pred_price=predictions).to_parquet(
        project_path("processed") / "forecast_test.parquet", index=False
    )
    log.info("saved %s and forecast_test.parquet", MODEL_FILE.name)
    return results


if __name__ == "__main__":
    configure_logging()
    main()
