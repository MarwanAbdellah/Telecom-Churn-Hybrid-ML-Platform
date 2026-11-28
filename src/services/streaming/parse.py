"""Kafka message bytes -> typed, validated live events with derived flags."""

from pyspark.sql import DataFrame
from pyspark.sql import functions as F
from pyspark.sql.types import DoubleType, LongType, StringType, StructField, StructType

from src.core.config import EVENT_TYPES
from src.warehouse.raw import LIVE_EVENT_COLUMNS

EVENT_SCHEMA = StructType(
    [
        StructField("event_id", StringType()),
        StructField("customer_id", LongType()),
        StructField("event_type", StringType()),
        StructField("usage_minutes", DoubleType()),
        StructField("data_gb", DoubleType()),
        StructField("created_at", StringType()),
    ]
)


def parse_events(raw: DataFrame) -> DataFrame:
    """Drop malformed events and derive support_call / late_payment from event_type."""
    events = raw.select(
        F.from_json(F.col("value").cast("string"), EVENT_SCHEMA).alias("e")
    ).select("e.*")
    return (
        events.withColumn("created_at", F.to_timestamp("created_at"))
        .filter(F.col("event_id").isNotNull() & F.col("customer_id").isNotNull())
        .filter(F.col("event_type").isin(*EVENT_TYPES))
        .filter(F.col("created_at").isNotNull())
        .fillna({"usage_minutes": 0.0, "data_gb": 0.0})
        .filter((F.col("usage_minutes") >= 0) & (F.col("data_gb") >= 0))
        .withColumn("support_call", (F.col("event_type") == "support").cast("int"))
        .withColumn("late_payment", (F.col("event_type") == "late_payment").cast("int"))
        .select(*LIVE_EVENT_COLUMNS)
    )
