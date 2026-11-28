"""Publish live events (keyed by customer_id) to telco.activity.raw.

    python -m src.services.streaming.producer --count 20
    python -m src.services.streaming.producer --customer-id 1024 --event-type support

Events are built by event_generator.py; this file only talks to Kafka.
"""

import argparse
import json

from confluent_kafka import Producer

from src.core.config import EVENT_TYPES, KAFKA_BOOTSTRAP, KAFKA_TOPIC
from src.core.logging_config import configure_logging, get_logger
from src.services.streaming.event_generator import generate_events

logger = get_logger(__name__)


def publish(events: list[dict]) -> None:
    producer = Producer({"bootstrap.servers": KAFKA_BOOTSTRAP})
    for event in events:
        producer.produce(
            KAFKA_TOPIC, key=str(event["customer_id"]), value=json.dumps(event).encode()
        )
        logger.info("Sent %s", json.dumps(event))
    unsent = producer.flush(10)
    if unsent:
        raise RuntimeError(f"{unsent} events not delivered to {KAFKA_BOOTSTRAP}")
    logger.info("Published %d events to %s", len(events), KAFKA_TOPIC)


def main() -> None:
    configure_logging()
    parser = argparse.ArgumentParser(description="Publish live telecom events")
    parser.add_argument("--count", type=int, default=20)
    parser.add_argument("--customer-id", type=int, help="send all events for one ID")
    parser.add_argument("--event-type", choices=EVENT_TYPES)
    args = parser.parse_args()
    publish(generate_events(args.count, args.customer_id, args.event_type))


if __name__ == "__main__":
    main()
