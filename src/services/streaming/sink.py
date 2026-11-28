"""Write each streaming micro-batch to raw.live_events."""

from pyspark.sql import DataFrame

from src.core.db import get_engine
from src.core.logging_config import get_logger
from src.warehouse.raw import insert_live_events

logger = get_logger(__name__)


def store_batch(batch: DataFrame, batch_id: int) -> None:
    """Idempotent insert: a replayed micro-batch skips events already stored."""
    rows = [tuple(r) for r in batch.collect()]
    if not rows:
        return
    engine = get_engine()
    try:
        insert_live_events(engine, rows)
    finally:
        engine.dispose()
    logger.info(
        "Micro-batch %d: %d events received (duplicates skipped)", batch_id, len(rows)
    )
