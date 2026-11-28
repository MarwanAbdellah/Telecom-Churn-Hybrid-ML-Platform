"""Batch ETL runner: one stage or all three.

    python -m src.pipelines.etl.batch_etl extract    # CSVs -> Bronze (extract.py)
    python -m src.pipelines.etl.batch_etl transform  # -> Silver (transform.py)
    python -m src.pipelines.etl.batch_etl load       # -> PostgreSQL raw (load.py)
    python -m src.pipelines.etl.batch_etl            # all three

Stages hand over through files (Bronze, Silver), so Airflow can run and retry
them as separate tasks. Full refresh: re-running gives the same result.
"""

import argparse

from src.core.config import SPARK_POSTGRES_PACKAGE
from src.core.logging_config import configure_logging
from src.core.spark_session import spark_session
from src.pipelines.etl.extract import extract
from src.pipelines.etl.load import load
from src.pipelines.etl.transform import transform


def main() -> None:
    configure_logging()
    parser = argparse.ArgumentParser(description="Telco batch ETL")
    parser.add_argument(
        "stage",
        nargs="?",
        default="all",
        choices=["extract", "transform", "load", "all"],
    )
    stage = parser.parse_args().stage

    if stage in ("extract", "all"):
        extract()
    if stage in ("transform", "load", "all"):
        spark = spark_session("telco-batch-etl", SPARK_POSTGRES_PACKAGE)
        try:
            if stage in ("transform", "all"):
                transform(spark)
            if stage in ("load", "all"):
                load(spark)
        finally:
            spark.stop()


if __name__ == "__main__":
    main()
