from pathlib import Path

# Project root (assuming this file is in src/)
PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"

# Raw data from API (Parquet)
RAW_PARQUET_FILE = RAW_DIR / "energy_raw.parquet"

# Processed, feature-enriched data
PROCESSED_FILE = PROCESSED_DIR / "energy_timeseries.parquet"

# Model paths
MODEL_DIR = PROJECT_ROOT / "models"
MODEL_DIR.mkdir(exist_ok=True)
PRICE_MODEL_FILE = MODEL_DIR / "price_forecast_model.pkl"

