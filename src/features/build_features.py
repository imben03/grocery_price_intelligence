"""Build the model table for price forecasting.

    python -m src.features.build_features

One row per item, state and week. The target is the median price
HORIZON_WEEKS ahead. Output: data/processed/model_table.parquet
"""

import logging

import pandas as pd

from src.utils.config import project_path
from src.utils.db import query
from src.utils.log import configure_logging

log = logging.getLogger(__name__)

HORIZON_WEEKS = 4
LAG_WEEKS = (1, 2, 4, 8, 12)
ROLLING_WEEKS = 4
SERIES_KEYS = ["item_code", "state"]
FUEL_COLUMNS = ("ron95", "diesel")


def load_weekly_prices() -> pd.DataFrame:
    df = query("SELECT * FROM marts.item_week_state ORDER BY item_code, state, week_start")
    df["week_start"] = pd.to_datetime(df["week_start"])
    return df


def load_weekly_fuel() -> pd.DataFrame | None:
    """Weekly average RON95 and diesel prices, or None if they aren't available."""
    path = project_path("raw") / "fuelprice.parquet"
    if not path.exists():
        log.warning("fuelprice.parquet not found, building without fuel features")
        return None

    fuel = pd.read_parquet(path)
    if "series_type" in fuel.columns:
        # The dataset also holds week-on-week changes; we only want price levels.
        fuel = fuel[fuel["series_type"] == "level"]

    columns = [c for c in FUEL_COLUMNS if c in fuel.columns]
    if not columns:
        log.warning("no fuel price columns found in %s", list(fuel.columns))
        return None

    # Align to Monday-start weeks, the same as DuckDB's date_trunc('week', ...)
    fuel["week_start"] = pd.to_datetime(fuel["date"]).dt.to_period("W-SUN").dt.start_time
    weekly = fuel.groupby("week_start", as_index=False)[columns].mean()
    return weekly.rename(columns={c: f"fuel_{c}" for c in columns})


def attach_fuel(prices: pd.DataFrame, fuel: pd.DataFrame) -> pd.DataFrame:
    """Join fuel prices on week, carrying the last known price forward.

    The fill happens on the weekly fuel series before the join, so values
    never leak from one item's rows into another's.
    """
    weeks = pd.DataFrame({"week_start": sorted(prices["week_start"].unique())})
    fuel = weeks.merge(fuel, on="week_start", how="outer").sort_values("week_start").ffill()
    return prices.merge(fuel, on="week_start", how="left")


def add_features(df: pd.DataFrame) -> pd.DataFrame:
    """Lag, change, stickiness and calendar features, plus the forecast target.

    Expects one row per item/state/week sorted by week within each series.
    Every feature only uses information available at week_start.
    """
    df = df.copy()
    price = df.groupby(SERIES_KEYS, observed=True)["median_price"]

    for lag in LAG_WEEKS:
        df[f"price_lag_{lag}"] = price.shift(lag)

    # Shift by one first so the current week's price isn't in its own average.
    roll_mean = price.transform(lambda s: s.shift(1).rolling(ROLLING_WEEKS).mean())
    roll_std = price.transform(lambda s: s.shift(1).rolling(ROLLING_WEEKS).std())
    df[f"price_roll_mean_{ROLLING_WEEKS}"] = roll_mean
    df[f"price_roll_std_{ROLLING_WEEKS}"] = roll_std

    # Scale-free versions, so one model can learn from RM 3 onions and
    # RM 30 rice at the same time.
    for lag in LAG_WEEKS:
        df[f"change_{lag}w"] = df["median_price"] / df[f"price_lag_{lag}"] - 1
    df["vs_roll_mean"] = df["median_price"] / roll_mean - 1
    df["roll_cv"] = roll_std / roll_mean

    # Grocery prices are sticky: how long a price has held says a lot about
    # whether it is about to move.
    changed = price.diff().fillna(0).ne(0)
    run_id = changed.groupby([df[k] for k in SERIES_KEYS], observed=True).cumsum()
    df["weeks_since_change"] = df.groupby([*SERIES_KEYS, run_id], observed=True).cumcount()

    df["week_of_year"] = df["week_start"].dt.isocalendar().week.astype(int)
    df["month"] = df["week_start"].dt.month

    df["target_price"] = price.shift(-HORIZON_WEEKS)
    return df


def main() -> pd.DataFrame:
    df = load_weekly_prices()

    fuel = load_weekly_fuel()
    if fuel is not None:
        df = attach_fuel(df, fuel)

    df = add_features(df)
    df[SERIES_KEYS] = df[SERIES_KEYS].astype("category")

    dest = project_path("processed") / "model_table.parquet"
    df.to_parquet(dest, index=False)
    log.info("saved %s: %s rows, %d columns", dest.name, f"{len(df):,}", df.shape[1])
    return df


if __name__ == "__main__":
    configure_logging()
    main()
