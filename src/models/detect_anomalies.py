"""Flag unusual weekly price movements per item and state.

Two methods, so you can compare them in notebook 06:
  1. Robust z-score of the weekly % change (simple, explainable)
  2. Isolation Forest on change + volatility features (ML)

Usage:
    python -m src.models.detect_anomalies
Output:
    data/processed/price_anomalies.parquet
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

from src.utils.config import project_path
from src.utils.db import query

Z_THRESHOLD = 3.5        # robust z-score cut-off
CONTAMINATION = 0.01     # Isolation Forest: expect ~1% anomalies


def robust_z(x: pd.Series) -> pd.Series:
    med = x.median()
    mad = (x - med).abs().median()
    return 0.6745 * (x - med) / mad if mad else pd.Series(0.0, index=x.index)


def main() -> pd.DataFrame:
    df = query("SELECT * FROM marts.item_week_state ORDER BY item_code, state, week_start")
    g = df.groupby(["item_code", "state"])["median_price"]
    df["pct_change_1w"] = g.pct_change()
    df["pct_change_4w"] = g.pct_change(4)
    df["volatility_8w"] = g.transform(lambda s: s.pct_change().rolling(8).std())
    df = df.dropna(subset=["pct_change_1w", "pct_change_4w", "volatility_8w"]).copy()

    # Method 1: robust z-score within each item-state series
    df["z_change"] = df.groupby(["item_code", "state"])["pct_change_1w"].transform(robust_z)
    df["flag_zscore"] = df["z_change"].abs() > Z_THRESHOLD

    # Method 2: Isolation Forest, fitted per item
    df["flag_iforest"] = False
    feats = ["pct_change_1w", "pct_change_4w", "volatility_8w"]
    for item, part in df.groupby("item_code"):
        if len(part) < 50:
            continue
        model = IsolationForest(contamination=CONTAMINATION, random_state=42)
        df.loc[part.index, "flag_iforest"] = model.fit_predict(part[feats].replace([np.inf, -np.inf], 0)) == -1

    df["flag_both"] = df["flag_zscore"] & df["flag_iforest"]
    dest = project_path("processed") / "price_anomalies.parquet"
    df.to_parquet(dest, index=False)
    print(f"  z-score flags {df.flag_zscore.sum():,} | iforest flags {df.flag_iforest.sum():,} "
          f"| both {df.flag_both.sum():,}")
    print(f"  saved {dest.name}")
    return df


if __name__ == "__main__":
    main()
