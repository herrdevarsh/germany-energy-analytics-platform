# ⚡ Germany Energy Analytics Platform

This project analyzes **German day-ahead electricity prices** and shows an end-to-end data pipeline:  
**API → Parquet → feature engineering → modeling → Streamlit dashboard.**

It answers questions like:
- How do prices behave by **hour**, **weekday**, and **season**?
- When do **high-price spikes** occur and how frequent are they?
- How do price levels and volatility change over time?

---

## 🔍 Screens & visuals

> Add PNGs to `docs/screenshots/` and use these paths.

![Overview dashboard](docs/screenshots/dashboard_overview.PNG)  
*Overview: KPIs, time series and key insights for the selected period.*

![Patterns dashboard](docs/screenshots/dashboard_patterns.PNG)  
*Patterns: average prices by hour of day and weekday.*

![Risk & extremes](docs/screenshots/dashboard_risk.PNG)  
*Risk: high-price threshold, share of extreme hours and most expensive days.*

---

## 🧩 Features

- **Data ingestion:** pulls hourly German day-ahead prices via public API and stores them as **Parquet**  
- **Transformations:** time-based features (hour, weekday, weekend), lags and rolling means  
- **Analytics:** KPIs, weekday/weekend comparison, peak vs night prices, distribution & volatility  
- **Risk view:** share of hours above a configurable high-price threshold + top expensive days  
- **UI:** Streamlit app with filters (date range, daily/hourly), tabs and interactive charts  

---

## 🛠 Tech stack

- **Python**, **pandas**, **numpy**
- **Parquet** for raw & processed data
- **scikit-learn** (simple price forecasting model)
- **Streamlit** for the dashboard

---

## 🔗 Pipeline overview

1. **Ingest:**  
   `src/ingest_data_api.py` calls an energy API and writes `data/raw/energy_raw.parquet`.

2. **Transform:**  
   `src/transform_data.py` cleans, adds time features, lags & rolling stats → `data/processed/energy_timeseries.parquet`.

3. **Model (optional):**  
   `src/forecast_prices.py` trains a basic regression model on engineered features.

4. **Dashboard:**  
   `dashboards/streamlit_app/app.py` loads the processed data and exposes a **multi-tab analytics UI**.

---

## 🚀 Quickstart

From the project root:

```bash
# 1) Create/activate venv, then:
pip install -r requirements.txt

# 2) Ingest a larger history (example: 2022–2024)
python -m src.ingest_data_api --start "2022-01-01" --end "2024-12-31"

# 3) Transform & feature-engineer
python -m src.transform_data

# 4) (Optional) Train price model
python -m src.forecast_prices

# 5) Run dashboard
streamlit run dashboards/streamlit_app/app.py
