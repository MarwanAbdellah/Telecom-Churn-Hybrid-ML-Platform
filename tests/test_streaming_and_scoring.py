import random

import pandas as pd

from src.core.config import EVENT_TYPES
from src.services.scoring.features import combine_live
from src.services.streaming.event_generator import make_event


def test_producer_event_matches_contract():
    rng = random.Random(1)
    for _ in range(50):
        event = make_event(1024, rng)
        assert set(event) == {
            "event_id",
            "customer_id",
            "event_type",
            "usage_minutes",
            "data_gb",
            "created_at",
        }
        assert event["event_type"] in EVENT_TYPES
        assert event["created_at"].endswith("Z")
        if event["event_type"] != "usage":
            assert event["usage_minutes"] == 0.0 and event["data_gb"] == 0.0


def _gold_row(**overrides):
    row = {
        "customer_id": 1,
        "avg_daily_minutes": 100.0,
        "avg_daily_data_gb": 1.0,
        "support_calls_30d": 1,
        "late_payments_30d": 0,
        "days_since_last_activity": 5,
        "active_days": 4,
        "total_minutes": 400.0,
        "total_data_gb": 4.0,
        "live_usage_events": None,
        "live_minutes": None,
        "live_data_gb": None,
        "live_support_calls": None,
        "live_late_payments": None,
        "live_active_days": None,
    }
    return {**row, **overrides}


def test_combine_live_without_events_keeps_gold():
    out = combine_live(pd.DataFrame([_gold_row()])).iloc[0]
    assert out["avg_daily_minutes"] == 100.0
    assert out["support_calls_30d"] == 1
    assert out["days_since_last_activity"] == 5


def test_combine_live_blends_recent_activity():
    row = _gold_row(
        live_usage_events=2,
        live_minutes=100.0,
        live_data_gb=1.0,
        live_support_calls=2,
        live_late_payments=1,
        live_active_days=1,
    )
    out = combine_live(pd.DataFrame([row])).iloc[0]
    assert out["avg_daily_minutes"] == 100.0  # (400 + 100) / (4 + 1)
    assert out["support_calls_30d"] == 3
    assert out["late_payments_30d"] == 1
    assert out["days_since_last_activity"] == 0
