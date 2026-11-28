"""Daily batch: validate -> extract -> transform -> load -> dbt Gold -> dbt tests.

Extract copies source CSVs to Bronze, transform writes Silver Parquet with
PySpark, load fills the PostgreSQL raw tables. Each step is its own process
(Spark gets a fresh JVM, dbt its own venv) and can be retried on its own.
The ML DAG is NOT triggered from here; run 02_ml_training_pipeline manually.
"""

import os
from datetime import datetime, timedelta

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import dag, task

# Both come from the Airflow image (infra/airflow.Dockerfile)
HOME = os.getenv("AIRFLOW_HOME", "/opt/airflow")
DBT_BIN = os.getenv("DBT_BIN", "/opt/dbt-venv/bin/dbt")
DBT = (
    f"{DBT_BIN} {{cmd}} --project-dir {HOME}/dbt/telco --profiles-dir {HOME}/dbt/telco"
    " --target-path /tmp/dbt-target --log-path /tmp/dbt-logs"
)


@dag(
    dag_id="01_batch_pipeline",
    description="CSV -> Bronze -> Silver Parquet -> PostgreSQL raw -> dbt Gold",
    schedule="@daily",
    start_date=datetime(2026, 11, 20),
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 1, "retry_delay": timedelta(seconds=30)},
    tags=["assignment05", "batch"],
)
def batch_pipeline():
    @task
    def prepare_source() -> dict:
        from scripts.validate_dataset import validate_source

        return validate_source()

    extract, transform, load = (
        BashOperator(
            task_id=stage,
            bash_command=f"cd {HOME} && python -m src.pipelines.etl.batch_etl {stage}",
        )
        for stage in ("extract", "transform", "load")
    )
    dbt_run = BashOperator(task_id="dbt_run", bash_command=DBT.format(cmd="run"))
    dbt_test = BashOperator(task_id="dbt_test", bash_command=DBT.format(cmd="test"))

    prepare_source() >> extract >> transform >> load >> dbt_run >> dbt_test


batch_pipeline()
