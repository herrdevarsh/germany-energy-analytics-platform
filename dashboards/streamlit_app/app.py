from pathlib import Path
import sys
from collections.abc import Sequence

import numpy as np
import pandas as pd
import streamlit as st

# ---- make project root importable ----
CURRENT_FILE = Path(__file__).resolve()
PROJECT_ROOT = CURRENT_FILE.parents[2]  # from dashboards/streamlit_app to repo root
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.config import PROCESSED_FILE  # type: ignore
from src.utils_io import read_parquet  # type: ignore


@st.cache_data
def load_data() -> pd.DataFrame:
    """Load processed Parquet and ensure basic time columns exist."""
    df = read_parquet(PROCESSED_FILE)
    df["timestamp"] = pd.to_datetime(df["timestamp"])

    if "hour" not in df.columns:
        df["hour"] = df["timestamp"].dt.hour
    if "day_of_week" not in df.columns:
        df["day_of_week"] = df["timestamp"].dt.dayofweek  # Monday=0
    if "date" not in df.columns:
        df["date"] = df["timestamp"].dt.date
    if "is_weekend" not in df.columns:
        df["is_weekend"] = df["day_of_week"].isin([5, 6]).astype(int)

    return df


def filter_data(df: pd.DataFrame) -> pd.DataFrame:
    st.sidebar.header("Filters")

    # --- Date presets ---
    min_ts = df["timestamp"].min()
    max_ts = df["timestamp"].max()
    min_date = min_ts.date()
    max_date = max_ts.date()

    preset = st.sidebar.radio(
        "Date range",
        options=[
            "Full history",
            "Last 30 days",
            "Last 90 days",
            "Year to date",
            "Custom",
        ],
        index=1,  # default: Last 30 days
    )

    if preset == "Full history":
        start_date, end_date = min_date, max_date

    elif preset == "Last 30 days":
        start_date = max_date - pd.Timedelta(days=30)
        end_date = max_date

    elif preset == "Last 90 days":
        start_date = max_date - pd.Timedelta(days=90)
        end_date = max_date

    elif preset == "Year to date":
        start_date = pd.to_datetime(f"{max_date.year}-01-01").date()
        end_date = max_date

    else:  # Custom
        date_range = st.sidebar.date_input(
            "Custom range",
            value=[min_date, max_date],
            min_value=min_date,
            max_value=max_date,
        )
        if isinstance(date_range, Sequence) and len(date_range) == 2:
            start_date, end_date = date_range
        else:
            start_date, end_date = min_date, max_date

    # Apply date filter
    mask = (df["timestamp"].dt.date >= start_date) & (
        df["timestamp"].dt.date <= end_date
    )
    df = df.loc[mask].copy()

    # --- Aggregation level ---
    agg_level = st.sidebar.selectbox(
        "Aggregation level",
        options=["Hourly (raw)", "Daily average"],
        index=0,
    )

    if agg_level == "Daily average":
        # Aggregate to daily level
        grouped = (
            df.groupby("date", as_index=False)
            .agg(
                {
                    "price_eur_mwh": "mean",
                    **({"load_mw": "mean"} if "load_mw" in df.columns else {}),
                }
            )
            .rename(columns={"date": "timestamp"})
        )

        grouped["timestamp"] = pd.to_datetime(grouped["timestamp"])
        # Recreate time-based features after aggregation
        grouped["day_of_week"] = grouped["timestamp"].dt.dayofweek
        grouped["is_weekend"] = grouped["day_of_week"].isin([5, 6]).astype(int)
        grouped["hour"] = 0  # dummy in daily mode
        grouped["date"] = grouped["timestamp"].dt.date

        df = grouped

    return df


def show_text_insights(df: pd.DataFrame):
    st.subheader("Summary insights (filtered period)")

    avg_price = df["price_eur_mwh"].mean()
    median_price = df["price_eur_mwh"].median()

    weekday_mean = df[df["is_weekend"] == 0]["price_eur_mwh"].mean()
    weekend_mean = df[df["is_weekend"] == 1]["price_eur_mwh"].mean()

    if "hour" in df.columns:
        peak = df[df["hour"].between(17, 21)]["price_eur_mwh"].mean()
        night = df[df["hour"].between(0, 5)]["price_eur_mwh"].mean()
    else:
        peak = np.nan
        night = np.nan

    st.markdown(
        f"""
- Average price in this period is **{avg_price:,.1f} €/MWh** (median: **{median_price:,.1f} €/MWh**).  
- Weekday prices average **{weekday_mean:,.1f} €/MWh**, weekends **{weekend_mean:,.1f} €/MWh**.  
- Evening peak hours (17–21h) average **{peak:,.1f} €/MWh**, nights (0–5h) **{night:,.1f} €/MWh**.
        """
    )


def show_kpis(df: pd.DataFrame):
    st.subheader("Key metrics")

    avg_price = df["price_eur_mwh"].mean()
    min_price = df["price_eur_mwh"].min()
    max_price = df["price_eur_mwh"].max()
    std_price = df["price_eur_mwh"].std()
    observations = len(df)

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Avg. price (€/MWh)", f"{avg_price:,.1f}")
    col2.metric("Min price (€/MWh)", f"{min_price:,.1f}")
    col3.metric("Max price (€/MWh)", f"{max_price:,.1f}")
    col4.metric("Std dev (€/MWh)", f"{std_price:,.1f}")

    st.caption(f"Data points in view: {observations:,}")

    if "load_mw" in df.columns:
        avg_load = df["load_mw"].mean()
        st.metric("Avg. load (MW)", f"{avg_load:,.0f}")


def show_time_series(df: pd.DataFrame):
    st.subheader("Price over time")
    st.line_chart(df.set_index("timestamp")["price_eur_mwh"])

    if "load_mw" in df.columns:
        st.subheader("Load over time")
        st.line_chart(df.set_index("timestamp")["load_mw"])


def show_patterns(df: pd.DataFrame):
    st.subheader("Patterns by hour and weekday")

    if "hour" in df.columns:
        hourly = df.groupby("hour", as_index=False)["price_eur_mwh"].mean()
        hourly = hourly.sort_values("hour")
        st.markdown("**Average price by hour of day**")
        st.bar_chart(hourly.set_index("hour")["price_eur_mwh"])

    weekday_map = {0: "Mon", 1: "Tue", 2: "Wed", 3: "Thu", 4: "Fri", 5: "Sat", 6: "Sun"}
    if "day_of_week" in df.columns:
        weekday = (
            df.groupby("day_of_week", as_index=False)["price_eur_mwh"]
            .mean()
            .sort_values("day_of_week")
        )
        weekday["weekday"] = weekday["day_of_week"].map(weekday_map)
        st.markdown("**Average price by weekday**")
        st.bar_chart(weekday.set_index("weekday")["price_eur_mwh"])


def show_risk_extremes(df: pd.DataFrame):
    st.subheader("Risk & extremes")

    if "date" not in df.columns:
        df["date"] = df["timestamp"].dt.date

    high_threshold = st.slider(
        "High price threshold (€/MWh)",
        min_value=float(df["price_eur_mwh"].min()),
        max_value=float(df["price_eur_mwh"].max()),
        value=float(np.percentile(df["price_eur_mwh"], 90)),
    )

    share_high = (df["price_eur_mwh"] > high_threshold).mean() * 100
    top_days = (
        df.groupby("date", as_index=False)["price_eur_mwh"]
        .mean()
        .sort_values("price_eur_mwh", ascending=False)
        .head(5)
    )

    col1, col2 = st.columns(2)
    col1.metric(
        "Share of hours above threshold",
        f"{share_high:,.1f} %",
        help="Percentage of time the price exceeded the selected high-price threshold.",
    )
    col2.write("**Top 5 most expensive days (avg price)**")
    col2.dataframe(
        top_days.rename(columns={"price_eur_mwh": "avg_price_eur_mwh"})
    )


def show_distribution(df: pd.DataFrame):
    st.subheader("Price distribution")

    bins = pd.interval_range(
        start=df["price_eur_mwh"].min(),
        end=df["price_eur_mwh"].max(),
        periods=20,
    )
    cats = pd.cut(df["price_eur_mwh"], bins)
    hist = cats.value_counts().sort_index()
    hist_df = pd.DataFrame(
        {"bin": hist.index.astype(str), "count": hist.values}
    ).set_index("bin")
    st.bar_chart(hist_df)

    st.markdown("**Descriptive statistics**")
    st.write(df["price_eur_mwh"].describe())


def show_raw_preview(df: pd.DataFrame):
    st.subheader("Sample data (last 50 rows)")
    st.dataframe(df.sort_values("timestamp").tail(50))


def main():
    st.set_page_config(
        page_title="Germany Energy Analytics",
        layout="wide",
        page_icon="⚡",
    )

    st.title("⚡ Germany Energy Analytics")
    st.caption(
        "Exploring German day-ahead electricity price patterns from an ingested API dataset."
    )

    df = load_data()
    df_filtered = filter_data(df)

    tab_overview, tab_patterns, tab_risk, tab_distribution, tab_data = st.tabs(
        ["Overview", "Patterns", "Risk & extremes", "Distribution", "Data"]
    )

    with tab_overview:
        show_text_insights(df_filtered)
        show_kpis(df_filtered)
        show_time_series(df_filtered)

    with tab_patterns:
        show_patterns(df_filtered)

    with tab_risk:
        show_risk_extremes(df_filtered)

    with tab_distribution:
        show_distribution(df_filtered)

    with tab_data:
        show_raw_preview(df_filtered)


if __name__ == "__main__":
    main()
