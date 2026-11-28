"""Routes that read the worker's stored scores from serving.predictions."""

from fastapi import APIRouter, HTTPException, Query

from src.core.db import get_engine
from src.core.logging_config import get_logger
from src.services.api.schemas import StoredPrediction
from src.warehouse import serving

logger = get_logger(__name__)
router = APIRouter(tags=["predictions"])
engine = get_engine()


def _db(query, *args):
    """Run a warehouse query; a database outage becomes a clear 503."""
    try:
        return query(engine, *args)
    except Exception as error:  # DB down -> clear 503 instead of a stack trace
        logger.exception("Database query failed")
        raise HTTPException(503, f"database unavailable: {error.__class__.__name__}")


@router.get("/predictions/recent", response_model=list[StoredPrediction])
def recent_predictions(limit: int = Query(20, ge=1, le=500)) -> list[dict]:
    return _db(serving.recent_predictions, limit)


@router.get("/customers/{customer_id}/risk", response_model=StoredPrediction)
def customer_risk(customer_id: int) -> dict:
    row = _db(serving.customer_prediction, customer_id)
    if row is None:
        raise HTTPException(404, f"no stored score for customer {customer_id}")
    return row


@router.get("/analytics/summary")
def analytics_summary() -> dict:
    rows = _db(serving.risk_summary)
    return {
        "total_scored": sum(r["customers"] for r in rows),
        "by_risk_level": {r["risk_level"]: r for r in rows},
    }
