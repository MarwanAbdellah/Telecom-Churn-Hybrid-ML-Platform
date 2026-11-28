"""SQL for the `raw` schema: customers, daily_activity (batch) and live_events.

Batch tables are bulk-loaded by Spark JDBC (src/pipelines/etl/load.py); this
module holds the row-level reads and writes the services need.
"""

from sqlalchemy import text

# Column order of raw.live_events (ingested_at is filled by the database)
LIVE_EVENT_COLUMNS = [
    "event_id",
    "customer_id",
    "event_type",
    "usage_minutes",
    "data_gb",
    "support_call",
    "late_payment",
    "created_at",
]

INSERT_LIVE_EVENTS_SQL = (
    f"INSERT INTO raw.live_events ({', '.join(LIVE_EVENT_COLUMNS)}) "
    f"VALUES ({', '.join(['%s'] * len(LIVE_EVENT_COLUMNS))}) "
    "ON CONFLICT (event_id) DO NOTHING"
)


def insert_live_events(engine, rows: list[tuple]) -> None:
    """Idempotent: events already stored (same event_id) are skipped."""
    with engine.begin() as conn:
        conn.exec_driver_sql(INSERT_LIVE_EVENTS_SQL, rows)


def random_customer_ids(engine, count: int) -> list[int]:
    with engine.connect() as conn:
        rows = conn.execute(
            text("SELECT customer_id FROM raw.customers ORDER BY random() LIMIT :n"),
            {"n": count},
        )
        return [r[0] for r in rows]
