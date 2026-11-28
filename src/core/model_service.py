"""Load the saved pipeline once and score records. Never trains.

Only the features the saved model was trained on are required; anything else
in a record is ignored. A record missing one of the model's features is
rejected with the exact missing names.
"""

import json
from functools import lru_cache

import joblib
import pandas as pd

from src.core.config import METRICS_PATH, MODEL_PATH
from src.core.logging_config import get_logger

logger = get_logger(__name__)


def risk_level(probability: float) -> str:
    """Risk contract: Low < 0.30 <= Medium < 0.70 <= High."""
    if probability < 0.30:
        return "Low"
    return "Medium" if probability < 0.70 else "High"


class MissingFeaturesError(ValueError):
    pass


def load_model():
    """(pipeline, model_version); reloads automatically after retraining."""
    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"{MODEL_PATH} missing; run the ML training DAG")
    return _load(MODEL_PATH, MODEL_PATH.stat().st_mtime_ns)


@lru_cache(maxsize=1)
def _load(path, mtime_ns):
    pipeline = joblib.load(path)
    version = json.loads(METRICS_PATH.read_text(encoding="utf-8"))["model_version"]
    logger.info("Loaded model %s from %s", version, path)
    return pipeline, version


def predict_frame(df: pd.DataFrame) -> pd.Series:
    """Churn probability for every row; df needs only the model's features."""
    pipeline, _ = load_model()
    needed = list(pipeline.feature_names_in_)
    missing = [f for f in needed if f not in df or df[f].isna().any()]
    if missing:
        raise MissingFeaturesError(f"missing model features: {missing}")
    return pd.Series(pipeline.predict_proba(df[needed])[:, 1], index=df.index)


def predict_one(record: dict) -> dict:
    probability = float(predict_frame(pd.DataFrame([record])).iloc[0])
    return {
        "prediction": int(probability >= 0.5),
        "churn_probability": round(probability, 4),
        "risk_level": risk_level(probability),
        "model_version": load_model()[1],
    }
