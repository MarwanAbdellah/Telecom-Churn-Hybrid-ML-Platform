"""Generate live telecom events for existing customers (no Kafka here).

Events follow the brief's JSON contract and never carry the churned label.
"""

import random
import uuid
from datetime import datetime, timezone

from src.core.config import EVENT_TYPES
from src.core.db import get_engine
from src.warehouse.raw import random_customer_ids


def make_event(
    customer_id: int, rng: random.Random, event_type: str | None = None
) -> dict:
    event_type = event_type or rng.choices(EVENT_TYPES, weights=[0.8, 0.12, 0.08])[0]
    usage = event_type == "usage"
    return {
        "event_id": f"evt-{uuid.uuid4().hex[:12]}",
        "customer_id": int(customer_id),
        "event_type": event_type,
        "usage_minutes": round(rng.gammavariate(2.5, 26), 2) if usage else 0.0,
        "data_gb": round(rng.gammavariate(2.1, 0.9), 3) if usage else 0.0,
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    }


def generate_events(
    count: int, customer_id: int | None = None, event_type: str | None = None
) -> list[dict]:
    """`count` events for one customer, or for random existing customers."""
    if customer_id:
        ids = [customer_id] * count
    else:
        ids = random_customer_ids(get_engine(), count)
        if not ids:
            raise RuntimeError("raw.customers is empty; run the batch pipeline first")
    rng = random.Random()
    return [make_event(cid, rng, event_type) for cid in ids]
