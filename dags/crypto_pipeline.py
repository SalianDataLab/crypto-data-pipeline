from __future__ import annotations

from datetime import datetime

from airflow import DAG
from airflow.operators.python import PythonOperator

from etl_jobs import run_extract, run_transform, run_load


with DAG(
    dag_id="crypto_data_pipeline",
    description="ETL pipeline for crypto prices (multi-sources)",
    start_date=datetime(2024, 1, 1),
    schedule="0 */4 * * *",
    catchup=False,
    tags=["crypto", "etl", "portfolio"],
) as dag:
    extract = PythonOperator(
        task_id="extract",
        python_callable=run_extract,
    )

    transform = PythonOperator(
        task_id="transform",
        python_callable=run_transform,
    )

    load = PythonOperator(
        task_id="load",
        python_callable=run_load,
    )

    extract >> transform >> load
