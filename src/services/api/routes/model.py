"""Routes backed by the saved model: health, model info, on-demand prediction."""

from fastapi import APIRouter, HTTPException

from src.core.logging_config import get_logger
from src.core.model_service import MissingFeaturesError, load_model, predict_one
from src.services.api.schemas import PredictRequest, PredictResponse

logger = get_logger(__name__)
router = APIRouter(tags=["model"])


def _model_or_503():
    try:
        return load_model()
    except FileNotFoundError as error:
        raise HTTPException(503, str(error))


@router.get("/health")
def health() -> dict:
    try:
        _, version = load_model()
    except FileNotFoundError:
        return {"status": "degraded", "model_loaded": False, "model_version": None}
    return {"status": "ok", "model_loaded": True, "model_version": version}


@router.get("/model/info")
def model_info() -> dict:
    pipeline, version = _model_or_503()
    return {"model_version": version, "features": list(pipeline.feature_names_in_)}


@router.post("/predict", response_model=PredictResponse)
def predict(request: PredictRequest) -> dict:
    _model_or_503()
    record = request.model_dump(exclude_none=True)
    try:
        result = predict_one(record)
    except MissingFeaturesError as error:
        logger.warning("Rejected prediction: %s", error)
        raise HTTPException(422, str(error))
    logger.info("Prediction %s (%s)", result["churn_probability"], result["risk_level"])
    return result
