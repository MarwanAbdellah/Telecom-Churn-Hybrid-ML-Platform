"""Create the Kafka topic telco.activity.raw (no-op if it exists).

python -m src.services.streaming.setup_topics
"""

from confluent_kafka.admin import AdminClient, NewTopic

from src.core.config import KAFKA_BOOTSTRAP, KAFKA_PARTITIONS, KAFKA_TOPIC
from src.core.logging_config import configure_logging, get_logger

logger = get_logger(__name__)


def main() -> None:
    configure_logging()
    admin = AdminClient({"bootstrap.servers": KAFKA_BOOTSTRAP})
    if KAFKA_TOPIC in admin.list_topics(timeout=10).topics:
        logger.info("Topic %s already exists", KAFKA_TOPIC)
        return
    futures = admin.create_topics(
        [NewTopic(KAFKA_TOPIC, num_partitions=KAFKA_PARTITIONS, replication_factor=1)]
    )
    futures[KAFKA_TOPIC].result()
    logger.info("Created topic %s (%d partitions)", KAFKA_TOPIC, KAFKA_PARTITIONS)


if __name__ == "__main__":
    main()
