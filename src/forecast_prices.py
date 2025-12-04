import joblib
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import train_test_split

from .config import PROCESSED_FILE, PRICE_MODEL_FILE
from .utils_io import read_parquet


def train_price_model():
    df = read_parquet(PROCESSED_FILE)

    feature_cols = [
        "hour",
        "day_of_week",
        "is_weekend",
    ] + [c for c in df.columns if c.startswith("price_lag_") or c.startswith("price_roll_mean_")]

    df = df.dropna(subset=feature_cols + ["price_eur_mwh"])

    X = df[feature_cols].values
    y = df["price_eur_mwh"].values

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, shuffle=False
    )

    model = RandomForestRegressor(
        n_estimators=200, max_depth=10, random_state=42, n_jobs=-1
    )
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)
    mae = mean_absolute_error(y_test, y_pred)
    print(f"Price model MAE on holdout set: {mae:.2f} €/MWh")

    joblib.dump(model, PRICE_MODEL_FILE)
    print(f"Saved model to {PRICE_MODEL_FILE}")


def main():
    train_price_model()


if __name__ == "__main__":
    main()
