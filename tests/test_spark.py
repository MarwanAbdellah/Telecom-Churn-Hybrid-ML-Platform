"""Spark transforms on tiny in-memory data. Skipped without PySpark or Java."""

import json
import shutil

import pytest

pytest.importorskip("pyspark")
if not shutil.which("java"):
    pytest.skip("Java not installed", allow_module_level=True)

from pyspark.sql import SparkSession  # noqa: E402

from src.pipelines.etl.transform import clean_events, daily_activity  # noqa: E402
from src.services.streaming.parse import parse_events  # noqa: E402


@pytest.fixture(scope="module")
def spark():
    session = SparkSession.builder.master("local[1]").appName("tests").getOrCreate()
    yield session
    session.stop()


def test_clean_and_group_daily_activity(spark):
    customers = spark.createDataFrame([(1,), (2,)], ["customer_id"])
    events = spark.createDataFrame(
        [
            ("e1", 1, "2026-11-09", 10.0, 1.0, 1, 0),
            ("e1", 1, "2026-11-09", 10.0, 1.0, 1, 0),  # duplicate event
            ("e2", 1, "2026-11-09", 5.0, 0.5, 0, 1),
            ("e3", 99, "2026-11-09", 5.0, 0.5, 0, 0),  # unknown customer
            ("e4", 2, "2026-11-09", -1.0, 0.5, 0, 0),  # negative usage
        ],
        "event_id string, customer_id int, activity_date string, "
        "usage_minutes double, data_gb double, support_call int, late_payment int",
    )
    rows = daily_activity(clean_events(events, customers)).collect()
    assert len(rows) == 1
    row = rows[0].asDict()
    assert row["customer_id"] == 1 and row["events"] == 2
    assert row["usage_minutes"] == 15.0
    assert row["support_calls"] == 1 and row["late_payments"] == 1


def test_parse_events_derives_flags_and_drops_invalid(spark):
    def msg(event_type, **extra):
        body = {
            "event_id": f"evt-{event_type}",
            "customer_id": 1024,
            "event_type": event_type,
            "usage_minutes": 0.0,
            "data_gb": 0.0,
            "created_at": "2026-11-21T10:00:00Z",
            **extra,
        }
        return (json.dumps(body).encode(),)

    raw = spark.createDataFrame(
        [msg("support"), msg("late_payment"), msg("usage"), msg("bogus")], ["value"]
    )
    rows = {r["event_type"]: r for r in parse_events(raw).collect()}
    assert set(rows) == {"support", "late_payment", "usage"}
    assert rows["support"]["support_call"] == 1 and rows["support"]["late_payment"] == 0
    assert rows["late_payment"]["late_payment"] == 1
    assert rows["usage"]["support_call"] == 0
