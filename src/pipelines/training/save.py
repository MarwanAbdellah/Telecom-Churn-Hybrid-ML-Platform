"""Write the model artifact and its metrics so running services can reload them."""

import json
import os

import joblib
from sklearn.pipeline import Pipeline

from src.core.config import METRICS_PATH, MODEL_PATH
from src.core.logging_config import get_logger

logger = get_logger(__name__)


def save_artifacts(pipeline: Pipeline, metrics: dict) -> None:
    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    # metrics first, then an atomic model swap: running services reload on the
    # model file change and never read a half-written artifact
    METRICS_PATH.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    tmp = MODEL_PATH.with_suffix(".tmp")
    joblib.dump(pipeline, tmp)
    os.replace(tmp, MODEL_PATH)
    # self-check: the artifact reloads without retraining and needs no dill
    assert b"dill" not in MODEL_PATH.read_bytes(), "artifact depends on dill"
    assert list(joblib.load(MODEL_PATH).feature_names_in_) == metrics["features"]
    logger.info("Saved %s (version %s)", MODEL_PATH, metrics["model_version"])
