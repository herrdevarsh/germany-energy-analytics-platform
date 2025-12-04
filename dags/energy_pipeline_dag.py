from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.python import PythonOperator

from germany_energy_analytics_platform.src.ingest_data import ingest_from_csv
from germany_energy_analytics_platform.src.transform_data import transform
from germany_energy_analytics_platform.src.forecast_prices import train_price_model

# Adjust module paths to match how you deploy this project in Airflow.

default_args = {
    "owner": "devarsh",
    "depends_on_past": False,
    "retries": 1,
    "retry_delay": timedelta(minutes=10),
}

with DAG(
    dag_id="energy_pipeline",
    default_args=default_args,
    description="Daily pipeline for German energy analytics",
    schedule_interval="@daily",
    start_date=datetime(2024, 1, 1),
    catchup=False,
    max_active_runs=1,
) as dag:

    def _ingest():
        # Here you'd call ingest_from_csv or an API-based ingestion
        # For Airflow, use a fixed path or environment variable
        from pathlib import Path
        from germany_energy_analytics_platform.src.config import RAW_PRICES_FILE

        ingest_from_csv(Path(str(RAW_PRICES_FILE)), RAW_PRICES_FILE)

    ingest_task = PythonOperator(
        task_id="ingest_raw_data",
        python_callable=_ingest,
    )

    transform_task = PythonOperator(
        task_id="transform_data",
        python_callable=transform,
    )

    train_model_task = PythonOperator(
        task_id="train_price_model",
        python_callable=train_price_model,
    )

    ingest_task >> transform_task >> train_model_task
