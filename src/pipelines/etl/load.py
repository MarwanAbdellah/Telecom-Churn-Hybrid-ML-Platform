"""Load: Silver Parquet -> PostgreSQL raw.customers / raw.daily_activity."""

from pyspark.sql import DataFrame

from src.core.config import JDBC_URL, POSTGRES_PASSWORD, POSTGRES_USER, SILVER_DIR
from src.core.logging_config import get_logger

logger = get_logger(__name__)

TABLES = {"customers": "raw.customers", "daily_activity": "raw.daily_activity"}


def write_postgres(df: DataFrame, table: str) -> None:
    # truncate keeps the table, keys and types created by infra/init.sql
    (
        df.write.format("jdbc")
        .option("url", JDBC_URL)
        .option("dbtable", table)
        .option("user", POSTGRES_USER)
        .option("password", POSTGRES_PASSWORD)
        .option("driver", "org.postgresql.Driver")
        .option("truncate", "true")
        .mode("overwrite")
        .save()
    )


def load(spark) -> dict:
    counts = {}
    for name, table in TABLES.items():
        path = SILVER_DIR / name
        if not path.exists():
            raise FileNotFoundError(f"{path} missing; run the transform stage first")
        df = spark.read.parquet(str(path))
        write_postgres(df, table)
        counts[table] = df.count()
        logger.info("Load: %s <- %d rows", table, counts[table])
    return counts
