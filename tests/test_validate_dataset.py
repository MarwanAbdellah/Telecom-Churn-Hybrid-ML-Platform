import pandas as pd
import pytest

from scripts.validate_dataset import validate_source

PROFILES = pd.DataFrame(
    {
        "customer_id": [1, 2],
        "age": [30, 40],
        "region": ["Cairo", "Alex"],
        "plan_type": ["Basic", "Plus"],
        "contract_type": ["Monthly", "Annual"],
        "tenure_months": [5, 20],
        "monthly_fee": [130, 250],
        "autopay": [0, 1],
        "churned": [1, 0],
    }
)
ACTIVITY = pd.DataFrame(
    {
        "event_id": ["20261109-0000000", "20261109-0000001"],
        "customer_id": [1, 2],
        "activity_date": ["2026-11-09", "2026-11-09"],
        "usage_minutes": [10.5, 3.0],
        "data_gb": [0.4, 0.1],
        "support_call": [0, 1],
        "late_payment": [0, 0],
    }
)


def _write(tmp_path, activity=ACTIVITY):
    PROFILES.to_csv(tmp_path / "customer_profiles.csv", index=False)
    activity.to_csv(tmp_path / "activity_2026-11-09.csv", index=False)


def test_valid_source_passes(tmp_path):
    _write(tmp_path)
    assert validate_source(tmp_path) == {
        "customers": 2,
        "activity_files": 1,
        "events": 2,
    }


@pytest.mark.parametrize(
    "change,message",
    [
        ({"customer_id": [1, 99]}, "unknown customer_id"),
        ({"event_id": ["a", "a"]}, "duplicate event_id"),
        ({"activity_date": ["2026-11-09", "2026-11-10"]}, "file date"),
        ({"support_call": [0, 2]}, "support_call not 0/1"),
    ],
)
def test_broken_activity_fails(tmp_path, change, message):
    _write(tmp_path, ACTIVITY.assign(**change))
    with pytest.raises(ValueError, match=message):
        validate_source(tmp_path)
