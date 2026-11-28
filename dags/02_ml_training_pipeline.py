"""Manual ML DAG: check Gold -> feature selection (train CV) -> train/evaluate/save.

No schedule: trigger it after 01_batch_pipeline has built Gold.
"""

import os
from datetime import datetime

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import dag, task

HOME = os.getenv("AIRFLOW_HOME", "/opt/airflow")


@dag(
    dag_id="02_ml_training_pipeline",
    description="Gold -> Filter/Wrapper/Embedded selection -> model + metrics",
    schedule=None,
    start_date=datetime(2026, 11, 20),
    catchup=False,
    max_active_runs=1,
    tags=["assignment05", "machine-learning"],
)
def ml_training_pipeline():
    @task
    def check_gold() -> dict:
        from src.pipelines.training.check_gold import check_gold
        from src.pipelines.training.data import load_gold

        return check_gold(load_gold())

    @task
    def feature_selection(gold: dict) -> dict:
        from src.pipelines.training.feature_selection import run

        summary = run()
        return {"best_method": summary["best_method"], **summary["methods"]}

    # own process: Airflow's task runner imports dill, which hooks pickle and
    # would make the saved model need dill wherever it is loaded
    train_evaluate_save = BashOperator(
        task_id="train_evaluate_save",
        bash_command=f"cd {HOME} && python -m src.pipelines.training.train",
    )

    feature_selection(check_gold()) >> train_evaluate_save


ml_training_pipeline()
