import argparse
from datetime import datetime
from typing import Optional

import pandas as pd
import requests

from .config import RAW_PARQUET_FILE
from .utils_io import write_parquet


BASE_URL = "https://api.energy-charts.info/price"


def fetch_day_ahead_prices(
    start: Optional[str] = None,
    end: Optional[str] = None,
    bidding_zone: str = "DE-LU",
) -> pd.DataFrame:
    """
    Fetch day-ahead prices for Germany (DE-LU) from Energy-Charts API.

    start / end: strings like '2024-01-01' (optional).
    If omitted, API will default to current day.
    """

    params = {
        "bzn": bidding_zone,
    }
    if start:
        params["start"] = start
    if end:
        params["end"] = end

    resp = requests.get(BASE_URL, params=params, timeout=30)
    resp.raise_for_status()
    data = resp.json()

    # Expected structure:
    # {
    #   "license_info": "...",
    #   "unix_seconds": [int, ...],
    #   "price": [float, ...],
    #   "unit": "EUR/MWh",
    #   "deprecated": false
    # }

    unix_seconds = data.get("unix_seconds", [])
    prices = data.get("price", [])

    if not unix_seconds or not prices or len(unix_seconds) != len(prices):
        raise ValueError("Unexpected response structure from Energy-Charts API.")

    df = pd.DataFrame(
        {
            "unix_seconds": unix_seconds,
            "price_eur_mwh": prices,
        }
    )

    # Convert unix seconds to UTC timestamp
    df["timestamp"] = pd.to_datetime(df["unix_seconds"], unit="s", utc=True)
    df = df[["timestamp", "price_eur_mwh"]].sort_values("timestamp").reset_index(
        drop=True
    )

    return df


def main():
    parser = argparse.ArgumentParser(
        description="Ingest German electricity day-ahead prices from Energy-Charts API."
    )
    parser.add_argument(
        "--start",
        type=str,
        default=None,
        help="Start date (e.g. 2024-01-01). Optional.",
    )
    parser.add_argument(
        "--end",
        type=str,
        default=None,
        help="End date (e.g. 2024-03-31). Optional.",
    )
    parser.add_argument(
        "--bzn",
        type=str,
        default="DE-LU",
        help="Bidding zone (default: DE-LU = Germany/Luxembourg).",
    )

    args = parser.parse_args()

    df = fetch_day_ahead_prices(start=args.start, end=args.end, bidding_zone=args.bzn)
    write_parquet(df, RAW_PARQUET_FILE)
    print(f"Fetched {len(df)} rows; written to {RAW_PARQUET_FILE}")


if __name__ == "__main__":
    main()
