from pathlib import Path
import sys

import streamlit as st
import pandas as pd

# ---- make project root importable ----
CURRENT_FILE = Path(__file__).resolve()
PROJECT_ROOT = CURRENT_FILE.parents[2]  # go up from dashboards/streamlit_app to project root
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import PROCESSED_FILE
from src.utils_io import read_parquet


@st.cache_data
def load_data() -> pd.DataFrame:
    df = read_parquet(PROCESSED_FILE)
    df["timestamp"] = pd.to_datetime(df["timestamp"])
    return df


def main():
    st.title("Germany Energy Analytics")

    df = load_data()

    st.sidebar.header("Filters")
    date_min = df["timestamp"].dt.date.min()
    date_max = df["timestamp"].dt.date.max()

    date_range = st.sidebar.date_input(
        "Date range",
        value=[date_min, date_max],
        min_value=date_min,
        max_value=date_max,
    )

    if len(date_range) == 2:
        start_date, end_date = date_range
        mask = (df["timestamp"].dt.date >= start_date) & (
            df["timestamp"].dt.date <= end_date
        )
        df_filtered = df.loc[mask].copy()
    else:
        df_filtered = df.copy()

    st.subheader("Price over time")
    st.line_chart(df_filtered.set_index("timestamp")["price_eur_mwh"])

    if "load_mw" in df_filtered.columns:
        st.subheader("Load over time")
        st.line_chart(df_filtered.set_index("timestamp")["load_mw"])

    st.subheader("Average price by hour of day")
    hourly = df_filtered.groupby("hour")["price_eur_mwh"].mean()
    st.bar_chart(hourly)

    st.subheader("Statistics")
    cols = ["price_eur_mwh"]
    if "load_mw" in df_filtered.columns:
        cols.append("load_mw")
    st.write(df_filtered[cols].describe())


if __name__ == "__main__":
    main()
