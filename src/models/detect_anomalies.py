"""Flag unusual weekly price moves for each item and state.

    python -m src.models.detect_anomalies

Two methods side by side, so they can be compared in notebook 06:
  - robust z-score of the weekly % change (simple and easy to explain)
  - Isolation Forest on change and volatility features

Output: data/processed/price_anomalies.parquet
"""

import logging

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

from src.utils.config import project_path
from src.utils.db import query
from src.utils.log import configure_logging

log = logging.getLogger(__name__)

SERIES_KEYS = ["item_code", "state"]
Z_THRESHOLD = 3.5  # Iglewicz & Hoaglin's usual cut-off for modified z-scores
CONTAMINATION = 0.01
MIN_ROWS_FOR_FOREST = 50
FOREST_FEATURES = ["pct_change_1w", "pct_change_4w", "volatility_8w"]


def robust_zscore(x: pd.Series) -> pd.Series:
    """Modified z-score based on the median and MAD, so one spike can't hide itself."""
    median = x.median()
    mad = (x - median).abs().median()
    if mad == 0 or np.isnan(mad):
        return pd.Series(0.0, index=x.index)
    return 0.6745 * (x - median) / mad


def add_change_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.sort_values([*SERIES_KEYS, "week_start"]).copy()
    price = df.groupby(SERIES_KEYS)["median_price"]

    df["pct_change_1w"] = price.pct_change(fill_method=None)
    df["pct_change_4w"] = price.pct_change(4, fill_method=None)
    df["volatility_8w"] = price.transform(lambda s: s.pct_change(fill_method=None).rolling(8).std())
    return df.dropna(subset=FOREST_FEATURES)


def flag_isolation_forest(df: pd.DataFrame) -> pd.Series:
    """Fit one forest per item: price behaviour differs a lot between, say, eggs and fish."""
    flags = pd.Series(False, index=df.index)
    for _, part in df.groupby("item_code"):
        if len(part) < MIN_ROWS_FOR_FOREST:
            continue
        forest = IsolationForest(contamination=CONTAMINATION, random_state=42)
        X = part[FOREST_FEATURES].replace([np.inf, -np.inf], 0)
        flags.loc[part.index] = forest.fit_predict(X) == -1
    return flags


def main() -> pd.DataFrame:
    df = add_change_features(query("SELECT * FROM marts.item_week_state"))

    df["z_change"] = df.groupby(SERIES_KEYS)["pct_change_1w"].transform(robust_zscore)
    df["flag_zscore"] = df["z_change"].abs() > Z_THRESHOLD
    df["flag_iforest"] = flag_isolation_forest(df)
    df["flag_both"] = df["flag_zscore"] & df["flag_iforest"]

    dest = project_path("processed") / "price_anomalies.parquet"
    df.to_parquet(dest, index=False)
    log.info(
        "flags: z-score %d, isolation forest %d, both %d",
        df["flag_zscore"].sum(),
        df["flag_iforest"].sum(),
        df["flag_both"].sum(),
    )
    return df


if __name__ == "__main__":
    configure_logging()
    main()
