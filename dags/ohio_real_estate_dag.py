"""
ohio_real_estate_pipeline — daily DAG

Schedule: every day at 07:00 UTC
Tasks:
  1. extract_and_load   → pulls Ohio listings, inserts into raw.listings
  2. dbt_run            → runs all dbt models (staging + marts)
  3. dbt_test           → validates data quality rules in schema.yml

Retry policy: 2 retries with 5-minute exponential backoff.
"""

import os
import subprocess
import logging
from datetime import datetime, timedelta

from airflow import DAG
from airflow.operators.python import PythonOperator
from airflow.operators.bash import BashOperator
from airflow.utils.dates import days_ago

log = logging.getLogger(__name__)

# ── Default args ──────────────────────────────────────────────────────────────

default_args = {
    "owner": "data-engineering",
    "depends_on_past": False,
    "email_on_failure": False,
    "email_on_retry": False,
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
    "retry_exponential_backoff": True,
}

# ── DAG definition ────────────────────────────────────────────────────────────

with DAG(
    dag_id="ohio_real_estate_pipeline",
    default_args=default_args,
    description="Daily Ohio RE ingestion → dbt transform → quality check",
    schedule_interval="0 7 * * *",       # 07:00 UTC daily
    start_date=days_ago(1),
    catchup=False,
    max_active_runs=1,
    tags=["ohio", "real-estate", "dbt"],
) as dag:

    # ── Task 1: Extract + Load ────────────────────────────────────────────────

    def extract_and_load(**context):
        """
        Import src modules and run the full extract→load cycle.
        PYTHONPATH in docker-compose points /opt/airflow so src/ is importable.

        Data source priority (set DATA_SOURCE env var to override):
          redfin           — free bulk CSV, no API key (default)
          zillow_research  — free ZHVI CSV, no API key
          realtor          — Realtor.com RapidAPI (needs REALTOR_API_KEY)
          sample           — synthetic data, always works
        """
        from src.extract import extract_ohio
        from src.load import load_to_postgres, row_count
        from src.config import DATA_SOURCE

        log.info("Starting extraction — source: %s", DATA_SOURCE)
        df = extract_ohio(source=DATA_SOURCE)

        log.info("Extracted %d rows total", len(df))
        inserted = load_to_postgres(df)
        log.info("Inserted %d new rows. DB total: %d", inserted, row_count())

        context["ti"].xcom_push(key="rows_inserted", value=inserted)

    task_extract = PythonOperator(
        task_id="extract_and_load",
        python_callable=extract_and_load,
        provide_context=True,
    )

    # ── Task 2: dbt run ───────────────────────────────────────────────────────

    DBT_DIR = "/opt/airflow/dbt"
    DBT_PROFILES_DIR = DBT_DIR        # profiles.yml lives next to dbt_project.yml

    task_dbt_run = BashOperator(
        task_id="dbt_run",
        bash_command=(
            f"cd {DBT_DIR} && "
            f"dbt run --profiles-dir {DBT_PROFILES_DIR} --target dev"
        ),
    )

    # ── Task 3: dbt test ──────────────────────────────────────────────────────

    task_dbt_test = BashOperator(
        task_id="dbt_test",
        bash_command=(
            f"cd {DBT_DIR} && "
            f"dbt test --profiles-dir {DBT_PROFILES_DIR} --target dev"
        ),
    )

    # ── Dependencies ──────────────────────────────────────────────────────────

    task_extract >> task_dbt_run >> task_dbt_test
