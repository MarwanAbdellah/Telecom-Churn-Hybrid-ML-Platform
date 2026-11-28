"""DAG integrity. Runs where Airflow is installed (the Airflow image); skipped
locally/CI, where `airflow dags list-import-errors` in the container covers it."""

from pathlib import Path

import pytest

DAGS = Path(__file__).resolve().parents[1] / "dags"


def test_dag_files_compile():
    for path in DAGS.glob("*.py"):
        compile(path.read_text(encoding="utf-8"), str(path), "exec")


def test_dags_load_with_expected_tasks():
    pytest.importorskip("airflow")
    from airflow.models import DagBag

    bag = DagBag(dag_folder=str(DAGS), include_examples=False)
    assert not bag.import_errors
    batch = bag.get_dag("01_batch_pipeline")
    ml = bag.get_dag("02_ml_training_pipeline")
    assert [t.task_id for t in batch.topological_sort()] == [
        "prepare_source",
        "extract",
        "transform",
        "load",
        "dbt_run",
        "dbt_test",
    ]
    assert ml.schedule is None or str(ml.timetable.summary) == "None"
    assert {t.task_id for t in ml.tasks} == {
        "check_gold",
        "feature_selection",
        "train_evaluate_save",
    }
