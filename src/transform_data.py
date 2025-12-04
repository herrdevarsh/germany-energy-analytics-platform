import pandas as pd

from .config import RAW_PARQUET_FILE, PROCESSED_FILE
from .utils_io import read_parquet, write_parquet


def add_time_features(df: pd.DataFrame) -> pd.DataFrame:
    df["timestamp"] = pd.to_datetime(df["timestamp"], utc=True, errors="coerce")
    df = df.dropna(subset=["timestamp"])
    df = df.sort_values("timestamp")

    df["date"] = df["timestamp"].dt.date
    df["hour"] = df["timestamp"].dt.hour
    df["day_of_week"] = df["timestamp"].dt.dayofweek  # Monday=0
    df["is_weekend"] = df["day_of_week"].isin([5, 6]).astype(int)

    return df


def add_lag_features(df: pd.DataFrame, lags=(1, 24)) -> pd.DataFrame:
    for lag in lags:
        df[f"price_lag_{lag}h"] = df["price_eur_mwh"].shift(lag)
    return df


def add_rolling_features(df: pd.DataFrame, windows=(24, 168)) -> pd.DataFrame:
    for w in windows:
        df[f"price_roll_mean_{w}h"] = (
            df["price_eur_mwh"].rolling(window=w, min_periods=int(w / 2)).mean()
        )
    return df


def transform() -> None:
    df = read_parquet(RAW_PARQUET_FILE)

    df = add_time_features(df)
    df = add_lag_features(df)
    df = add_rolling_features(df)

    # Drop rows with NaN introduced by lag/rolling
    df = df.dropna().reset_index(drop=True)

    write_parquet(df, PROCESSED_FILE)
    print(f"Processed data written to {PROCESSED_FILE}")


def main():
    transform()


if __name__ == "__main__":
    main()
