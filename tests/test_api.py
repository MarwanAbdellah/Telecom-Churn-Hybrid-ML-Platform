from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from src.services.api import main
from src.services.api.routes import predictions

PDF_EXAMPLE = {
    "region": "Cairo",
    "plan_type": "Basic",
    "contract_type": "Monthly",
    "age": 35,
    "tenure_months": 12,
    "monthly_fee": 200,
    "autopay": 1,
    "avg_daily_minutes": 50,
    "avg_daily_data_gb": 1.2,
    "support_calls_30d": 1,
    "late_payments_30d": 0,
    "days_since_last_activity": 2,
}


@pytest.fixture
def client(saved_model):
    return TestClient(main.app)


def test_health(client):
    body = client.get("/health").json()
    assert body["status"] == "ok" and body["model_loaded"]


def test_predict_full_12_feature_request(client):
    response = client.post("/predict", json=PDF_EXAMPLE)
    assert response.status_code == 200
    body = response.json()
    assert body["prediction"] in (0, 1)
    assert body["risk_level"] in ("Low", "Medium", "High")


def test_predict_accepts_only_the_models_features(client):
    features = client.get("/model/info").json()["features"]
    body = {k: v for k, v in PDF_EXAMPLE.items() if k in features}
    assert len(body) < len(PDF_EXAMPLE)  # removed features are not required
    assert client.post("/predict", json=body).status_code == 200


def test_predict_missing_model_feature_is_422(client):
    body = {k: v for k, v in PDF_EXAMPLE.items() if k != "tenure_months"}
    response = client.post("/predict", json=body)
    assert response.status_code == 422
    assert "tenure_months" in response.text


@pytest.mark.parametrize(
    "bad", [{"churned": 1}, {"customer_id": 5}, {"region": "Mars"}, {"age": -1}]
)
def test_predict_rejects_label_ids_and_invalid_values(client, bad):
    assert client.post("/predict", json={**PDF_EXAMPLE, **bad}).status_code == 422


def test_recent_predictions_reads_stored_scores(client, monkeypatch):
    row = {
        "customer_id": 1024,
        "churn_probability": 0.81,
        "risk_level": "High",
        "model_version": "v1",
        "updated_at": datetime.now(timezone.utc),
    }
    monkeypatch.setattr(
        predictions.serving, "recent_predictions", lambda engine, limit: [row]
    )
    response = client.get("/predictions/recent?limit=5")
    assert response.status_code == 200
    assert response.json()[0]["customer_id"] == 1024
