"""Kafka telco.activity.raw -> Spark Structured Streaming -> raw.live_events.

    python -m src.services.streaming.streaming_processor

Runs forever as its own service (never inside an Airflow task). Parsing lives
in parse.py, the database write in sink.py; this file only wires the stream.
"""

import pyspark

from src.core.config import (
    CHECKPOINT_DIR,
    KAFKA_BOOTSTRAP,
    KAFKA_STARTING_OFFSETS,
    KAFKA_TOPIC,
    SPARK_KAFKA_PACKAGE,
    STREAM_TRIGGER,
)
from src.core.logging_config import configure_logging, get_logger
from src.core.spark_session import spark_session
from src.services.streaming.parse import parse_events
from src.services.streaming.sink import store_batch

logger = get_logger(__name__)

# Spark 4.x is built for Scala 2.13; the connector version must equal pyspark's
KAFKA_PACKAGE = (
    SPARK_KAFKA_PACKAGE
    or f"org.apache.spark:spark-sql-kafka-0-10_2.13:{pyspark.__version__}"
)


def main() -> None:
    configure_logging()
    spark = spark_session("telco-streaming", packages=KAFKA_PACKAGE)
    raw = (
        spark.readStream.format("kafka")
        .option("kafka.bootstrap.servers", KAFKA_BOOTSTRAP)
        .option("subscribe", KAFKA_TOPIC)
        .option("startingOffsets", KAFKA_STARTING_OFFSETS)
        .load()
    )
    query = (
        parse_events(raw)
        .writeStream.foreachBatch(store_batch)
        .option("checkpointLocation", str(CHECKPOINT_DIR / "live_events"))
        .trigger(processingTime=STREAM_TRIGGER)
        .start()
    )
    logger.info("Streaming %s -> raw.live_events", KAFKA_TOPIC)
    query.awaitTermination()


if __name__ == "__main__":
    main()
