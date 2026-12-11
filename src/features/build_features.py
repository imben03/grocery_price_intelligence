"""Build the model table for price forecasting.

One row = one item, in one state, in one week.
Target = median price HORIZON weeks ahead.

Usage:
    python -m src.features.build_features
Output:
    data/processed/model_table.parquet
"""
from __future__ import annotations

import pandas as pd

from src.utils.config import project_path
from src.utils.db import query

HORIZON = 4               # forecast 4 weeks ahead
LAGS = [1, 2, 4, 8, 12]   # weeks of past prices used as features


def load_weekly_prices() -> pd.DataFrame:
    df = query("SELECT * FROM marts.item_week_state ORDER BY item_code, state, week_start")
    df["week_start"] = pd.to_datetime(df["week_start"])
    return df


def load_fuel_weekly() -> pd.DataFrame | None:
    """Weekly RON95 / diesel prices, if fetch_datagovmy has been run.

    Column names depend on the data.gov.my dataset - print them once in
    notebook 04 and adjust FUEL_COLUMNS if needed.
    """
    path = project_path("raw") / "fuelprice.parquet"
    if not path.exists():
        print("  fuelprice.parquet not found - skipping fuel features")
        return None
    fuel = pd.read_parquet(path)
    if "series_type" in fuel.columns:            # keep price levels, not changes
        fuel = fuel[fuel["series_type"] == "level"]
    fuel_columns = [c for c in ("ron95", "diesel") if c in fuel.columns]
    if not fuel_columns:
        print(f"  fuel columns not recognised: {list(fuel.columns)}")
        return None
    fuel["week_start"] = pd.to_datetime(fuel["date"]).dt.to_period("W-SUN").dt.start_time
    return fuel.groupby("week_start")[fuel_columns].mean().add_prefix("fuel_").reset_index()


def add_features(df: pd.DataFrame) -> pd.DataFrame:
    g = df.groupby(["item_code", "state"])["median_price"]

    for lag in LAGS:
        df[f"price_lag_{lag}"] = g.shift(lag)
    df["price_roll_mean_4"] = g.transform(lambda s: s.shift(1).rolling(4).mean())
    df["price_roll_std_4"] = g.transform(lambda s: s.shift(1).rolling(4).std())
    df["pct_change_4w"] = df["median_price"] / df["price_lag_4"] - 1

    df["week_of_year"] = df["week_start"].dt.isocalendar().week.astype(int)
    df["month"] = df["week_start"].dt.month

    # Target: price HORIZON weeks from now
    df["target_price"] = g.shift(-HORIZON)
    return df


def main() -> pd.DataFrame:
    df = load_weekly_prices()
    fuel = load_fuel_weekly()
    if fuel is not None:
        # Fill fuel prices forward week by week, then attach to every row
        all_weeks = pd.DataFrame({"week_start": sorted(df["week_start"].unique())})
        fuel = all_weeks.merge(fuel, on="week_start", how="outer").sort_values("week_start").ffill()
        df = df.merge(fuel, on="week_start", how="left")

    df = add_features(df)
    df["state"] = df["state"].astype("category")
    df["item_code"] = df["item_code"].astype("category")

    dest = project_path("processed") / "model_table.parquet"
    df.to_parquet(dest, index=False)
    print(f"  saved {dest.name}: {len(df):,} rows, {df.shape[1]} columns")
    return df


if __name__ == "__main__":
    main()
