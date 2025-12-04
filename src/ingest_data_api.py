import argparse
from datetime import datetime
from typing import Optional, List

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
    Fetch day-ahead prices for Germany (DE-LU) from Energy-Charts API
    for a given date range [start, end].

    start / end: 'YYYY-MM-DD' strings (inclusive range, depending on API behaviour).
    """

    params = {"bzn": bidding_zone}
    if start:
        params["start"] = start
    if end:
        params["end"] = end

    resp = requests.get(BASE_URL, params=params, timeout=30)
    resp.raise_for_status()
    data = resp.json()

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
    df["timestamp"] = pd.to_datetime(df["unix_seconds"], unit="s", utc=True)
    df = df[["timestamp", "price_eur_mwh"]].sort_values("timestamp").reset_index(drop=True)
    return df


def fetch_range_in_chunks(
    start: str,
    end: str,
    bidding_zone: str = "DE-LU",
    freq: str = "M",  # chunk frequency, e.g. 'M' for monthly
) -> pd.DataFrame:
    """
    Fetch a long date range by splitting it into chunks (e.g. monthly) and concatenating.
    This helps if the API doesn't like very large ranges in one call.
    """

    start_dt = pd.to_datetime(start)
    end_dt = pd.to_datetime(end)

    if start_dt >= end_dt:
        raise ValueError("start must be before end")

    # Generate chunk boundaries
    # e.g. for freq='M', we'll iterate month by month.
    boundaries = pd.date_range(start=start_dt, end=end_dt, freq=freq).to_list()
    if boundaries[-1] != end_dt:
        boundaries.append(end_dt)

    dfs: List[pd.DataFrame] = []
    for i in range(len(boundaries) - 1):
        chunk_start = boundaries[i]
        chunk_end = boundaries[i + 1]

        chunk_start_str = chunk_start.strftime("%Y-%m-%d")
        chunk_end_str = chunk_end.strftime("%Y-%m-%d")

        print(f"Fetching chunk {i+1}/{len(boundaries)-1}: {chunk_start_str} to {chunk_end_str}")
        df_chunk = fetch_day_ahead_prices(
            start=chunk_start_str,
            end=chunk_end_str,
            bidding_zone=bidding_zone,
        )
        dfs.append(df_chunk)

    if not dfs:
        raise ValueError("No data fetched for given range.")

    df_all = (
        pd.concat(dfs)
        .drop_duplicates(subset=["timestamp"])
        .sort_values("timestamp")
        .reset_index(drop=True)
    )
    return df_all


def main():
    parser = argparse.ArgumentParser(
        description="Ingest German electricity day-ahead prices from Energy-Charts API."
    )
    parser.add_argument(
        "--start",
        type=str,
        required=True,
        help="Start date (e.g. 2022-01-01).",
    )
    parser.add_argument(
        "--end",
        type=str,
        required=True,
        help="End date (e.g. 2024-12-31).",
    )
    parser.add_argument(
        "--bzn",
        type=str,
        default="DE-LU",
        help="Bidding zone (default: DE-LU = Germany/Luxembourg).",
    )

    args = parser.parse_args()

    df = fetch_range_in_chunks(
        start=args.start,
        end=args.end,
        bidding_zone=args.bzn,
        freq="M",  # monthly chunks
    )
    write_parquet(df, RAW_PARQUET_FILE)
    print(f"Fetched {len(df)} rows; written to {RAW_PARQUET_FILE}")


if __name__ == "__main__":
    main()
