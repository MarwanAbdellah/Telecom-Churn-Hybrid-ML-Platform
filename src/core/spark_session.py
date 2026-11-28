"""SparkSession factory shared by the batch ETL and the streaming processor."""

from pathlib import Path

from pyspark.sql import SparkSession

from src.core.config import SPARK_DRIVER_MEMORY, SPARK_MASTER


def spark_session(app_name: str, packages: str) -> SparkSession:
    spark = (
        SparkSession.builder.appName(app_name)
        .master(SPARK_MASTER)
        .config("spark.jars.packages", packages)
        .config("spark.jars.ivy", str(Path.home() / ".ivy2"))  # cached in a volume
        .config("spark.driver.memory", SPARK_DRIVER_MEMORY)
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.ui.showConsoleProgress", "false")  # no progress bars in logs
        .getOrCreate()
    )
    # Spark's INFO output would bury the pipeline's own log lines
    spark.sparkContext.setLogLevel("WARN")
    return spark
