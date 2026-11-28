"""Transform: Bronze CSVs -> clean, grouped Silver Parquet (PySpark)."""

from pyspark.sql import DataFrame
from pyspark.sql import functions as F
from pyspark.sql.types import (
    DateType,
    DoubleType,
    IntegerType,
    StringType,
    StructField,
    StructType,
)

from src.core.config import BRONZE_DIR, SILVER_DIR
from src.core.logging_config import get_logger

logger = get_logger(__name__)

# Explicit schemas (data/DATASET_CARD.md): no inference pass over the CSVs, and a
# value that doesn't fit its type becomes null, which the cleaning below drops
CUSTOMER_SCHEMA = StructType(
    [
        StructField("customer_id", IntegerType()),
        StructField("age", IntegerType()),
        StructField("region", StringType()),
        StructField("plan_type", StringType()),
        StructField("contract_type", StringType()),
        StructField("tenure_months", IntegerType()),
        StructField("monthly_fee", DoubleType()),
        StructField("autopay", IntegerType()),
        StructField("churned", IntegerType()),
    ]
)
ACTIVITY_SCHEMA = StructType(
    [
        StructField("event_id", StringType()),
        StructField("customer_id", IntegerType()),
        StructField("activity_date", DateType()),
        StructField("usage_minutes", DoubleType()),
        StructField("data_gb", DoubleType()),
        StructField("support_call", IntegerType()),
        StructField("late_payment", IntegerType()),
    ]
)


def clean_customers(df: DataFrame) -> DataFrame:
    """Drop incomplete rows (including values that failed the schema) and bad flags."""
    return (
        df.dropna()
        .dropDuplicates(["customer_id"])
        .filter((F.col("age") >= 18) & (F.col("tenure_months") >= 0))
        .filter(F.col("churned").isin(0, 1) & F.col("autopay").isin(0, 1))
    )


def clean_events(events: DataFrame, customers: DataFrame) -> DataFrame:
    """Drop broken rows, duplicate events and events of unknown customers."""
    return (
        events.dropna()  # also drops values that failed ACTIVITY_SCHEMA
        .dropDuplicates(["event_id"])
        .filter((F.col("usage_minutes") >= 0) & (F.col("data_gb") >= 0))
        .join(customers.select("customer_id"), "customer_id", "left_semi")
    )


def daily_activity(events: DataFrame) -> DataFrame:
    """Group events to one row per customer per day."""
    return events.groupBy("customer_id", "activity_date").agg(
        F.count("*").cast("int").alias("events"),
        F.round(F.sum("usage_minutes"), 2).alias("usage_minutes"),
        F.round(F.sum("data_gb"), 3).alias("data_gb"),
        F.sum("support_call").cast("int").alias("support_calls"),
        F.sum("late_payment").cast("int").alias("late_payments"),
    )


def transform(spark) -> dict:
    """Bronze CSVs -> Silver Parquet (customers + customer-day activity)."""
    raw_customers = spark.read.csv(
        str(BRONZE_DIR / "customer_profiles.csv"), header=True, schema=CUSTOMER_SCHEMA
    )
    events = spark.read.csv(
        str(BRONZE_DIR / "activity_*.csv"), header=True, schema=ACTIVITY_SCHEMA
    )

    customers = clean_customers(raw_customers)
    clean = clean_events(events, customers)
    daily = daily_activity(clean)

    customers.write.mode("overwrite").parquet(str(SILVER_DIR / "customers"))
    daily.write.mode("overwrite").partitionBy("activity_date").parquet(
        str(SILVER_DIR / "daily_activity")
    )
    counts = {
        "raw_customers": raw_customers.count(),
        "silver_customers": customers.count(),
        "raw_events": events.count(),
        "clean_events": clean.count(),
        "silver_daily_rows": daily.count(),
    }
    dropped = counts["raw_events"] - counts["clean_events"]
    if dropped:
        logger.warning("Transform: dropped %d invalid or duplicate events", dropped)
    logger.info("Transform: wrote Silver Parquet to %s %s", SILVER_DIR, counts)
    return counts
