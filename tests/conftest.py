import json

import joblib
import numpy as np
import pandas as pd
import pytest

from src.core import model_service
from src.core.config import CONTRACT_TYPES, PLAN_TYPES, REGIONS
from src.pipelines.training.train import train_and_evaluate

SELECTED = ["tenure_months", "autopay", "support_calls_30d", "late_payments_30d"]


@pytest.fixture(scope="session")
def gold_df() -> pd.DataFrame:
    """Small Gold-shaped table whose label depends on a few known features."""
    rng = np.random.default_rng(0)
    n = 3000
    df = pd.DataFrame(
        {
            "customer_id": np.arange(1, n + 1),
            "snapshot_date": "2026-11-20",
            "region": rng.choice(REGIONS, n),
            "plan_type": rng.choice(PLAN_TYPES, n),
            "contract_type": rng.choice(CONTRACT_TYPES, n),
            "age": rng.integers(18, 76, n),
            "tenure_months": rng.integers(1, 73, n),
            "monthly_fee": rng.integers(130, 490, n).astype(float),
            "autopay": rng.binomial(1, 0.6, n),
            "avg_daily_minutes": rng.gamma(2.5, 26, n).round(2),
            "avg_daily_data_gb": rng.gamma(2.1, 0.9, n).round(3),
            "support_calls_30d": rng.poisson(0.5, n),
            "late_payments_30d": rng.poisson(0.2, n),
            "days_since_last_activity": rng.integers(0, 12, n),
            "active_days": rng.integers(1, 12, n),
        }
    )
    score = (
        -0.5
        + 1.0 * (df["contract_type"] == "Monthly")
        - 0.04 * df["tenure_months"]
        + 0.8 * (df["autopay"] == 0)
        + 0.7 * df["support_calls_30d"]
        + 0.9 * df["late_payments_30d"]
    )
    df["churned"] = rng.binomial(1, 1 / (1 + np.exp(-score)))
    df["total_minutes"] = df["avg_daily_minutes"] * df["active_days"]
    df["total_data_gb"] = df["avg_daily_data_gb"] * df["active_days"]
    return df


@pytest.fixture
def saved_model(gold_df, tmp_path, monkeypatch):
    """Train on the fixture Gold with SELECTED numeric features and point the
    model service at the saved artifact."""
    pipeline, metrics = train_and_evaluate(gold_df, SELECTED)
    model_path, metrics_path = tmp_path / "model.joblib", tmp_path / "metrics.json"
    joblib.dump(pipeline, model_path)
    metrics_path.write_text(json.dumps(metrics), encoding="utf-8")
    monkeypatch.setattr(model_service, "MODEL_PATH", model_path)
    monkeypatch.setattr(model_service, "METRICS_PATH", metrics_path)
    model_service._load.cache_clear()
    yield metrics
    model_service._load.cache_clear()
