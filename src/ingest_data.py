import argparse
from pathlib import Path

import pandas as pd

from .config import RAW_DIR, RAW_PRICES_FILE
from .utils_io import ensure_parent_dir


def ingest_from_csv(source_file: Path, target_file: Path) -> None:
    """
    Read a raw CSV from source_file and store a normalised version in target_file.
    You can adjust column names here to match your real dataset.
    """
    df = pd.read_csv(source_file)

    # Normalise column names (example: adapt to your real file)
    df.columns = [c.strip().lower() for c in df.columns]

    # Expect at least: timestamp, price, load
    rename_map = {}
    if "timestamp" not in df.columns:
        # Try some common variants; extend as needed
        for candidate in ["time", "datetime", "date_time", "datum"]:
            if candidate in df.columns:
                rename_map[candidate] = "timestamp"
                break
    if "price_eur_mwh" not in df.columns:
        for candidate in ["price", "euro_mwh", "day_ahead_price_eur_mwh"]:
            if candidate in df.columns:
                rename_map[candidate] = "price_eur_mwh"
                break
    if "load_mw" not in df.columns:
        for candidate in ["load", "consumption_mw", "demand_mw"]:
            if candidate in df.columns:
                rename_map[candidate] = "load_mw"
                break

    df = df.rename(columns=rename_map)

    required = {"timestamp", "price_eur_mwh"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"Missing required columns after normalisation: {missing}")

    # Basic cleaning: drop fully missing rows, sort by time
    df = df.dropna(subset=["timestamp", "price_eur_mwh"])
    df = df.sort_values("timestamp")

    ensure_parent_dir(target_file)
    df.to_csv(target_file, index=False)
    print(f"Ingested data written to {target_file}")


def main():
    parser = argparse.ArgumentParser(
        description="Ingest raw energy price data into a normalised CSV file."
    )
    parser.add_argument(
        "--source-file",
        type=str,
        required=True,
        help="Path to the raw CSV file containing energy data.",
    )
    parser.add_argument(
        "--target-file",
        type=str,
        default=str(RAW_PRICES_FILE),
        help=f"Target CSV path (default: {RAW_PRICES_FILE})",
    )

    args = parser.parse_args()
    source_file = Path(args.source_file)
    target_file = Path(args.target_file)

    if not source_file.exists():
        raise FileNotFoundError(source_file)

    ingest_from_csv(source_file, target_file)


if __name__ == "__main__":
    main()
