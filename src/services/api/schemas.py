"""Pydantic contracts for the API.

Every feature is optional here on purpose: the saved model decides which ones
it needs (src.core.model_service checks them), so a request carrying only the
selected features is valid and removed features are never required.
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class PredictRequest(BaseModel):
    # churned / customer_id are not features: reject them instead of ignoring
    model_config = ConfigDict(extra="forbid")

    region: Literal["Cairo", "Alex", "Delta", "UpperEgypt"] | None = None
    plan_type: Literal["Basic", "Plus", "Premium"] | None = None
    contract_type: Literal["Monthly", "Annual"] | None = None
    age: int | None = Field(None, ge=18, le=100)
    tenure_months: int | None = Field(None, ge=0, le=600)
    monthly_fee: float | None = Field(None, ge=0)
    autopay: Literal[0, 1] | None = None
    avg_daily_minutes: float | None = Field(None, ge=0)
    avg_daily_data_gb: float | None = Field(None, ge=0)
    support_calls_30d: int | None = Field(None, ge=0)
    late_payments_30d: int | None = Field(None, ge=0)
    days_since_last_activity: int | None = Field(None, ge=0)


class PredictResponse(BaseModel):
    prediction: int
    churn_probability: float
    risk_level: Literal["Low", "Medium", "High"]
    model_version: str


class StoredPrediction(BaseModel):
    customer_id: int
    churn_probability: float
    risk_level: str
    model_version: str
    updated_at: datetime
