"""Train the churn model on Gold, evaluate once on the held-out test split, save.

    python -m src.pipelines.training.train

Model inputs = the 3 categorical features + the numeric features chosen by
feature_selection.py. A baseline with all 12 features is evaluated on the same
test split for comparison (evaluate.py). Preprocessing is fitted here only,
inside the saved Pipeline (save.py); the worker and the API load that artifact.
"""

import json
from datetime import datetime, timezone

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from src.core.config import CATEGORICAL, NUMERIC, RANDOM_STATE, SELECTION_PATH, TARGET
from src.core.logging_config import configure_logging, get_logger
from src.pipelines.training.data import load_gold, split
from src.pipelines.training.evaluate import evaluate
from src.pipelines.training.save import save_artifacts

logger = get_logger(__name__)


def build_pipeline(numeric: list[str]) -> Pipeline:
    preprocess = ColumnTransformer(
        [
            ("numeric", StandardScaler(), numeric),
            ("categorical", OneHotEncoder(handle_unknown="ignore"), CATEGORICAL),
        ]
    )
    model = LogisticRegression(
        class_weight="balanced", max_iter=1000, random_state=RANDOM_STATE
    )
    return Pipeline([("preprocess", preprocess), ("model", model)])


def fit(train: pd.DataFrame, numeric: list[str]) -> Pipeline:
    pipeline = build_pipeline(numeric)
    pipeline.fit(train[CATEGORICAL + numeric], train[TARGET])
    return pipeline


def train_and_evaluate(df: pd.DataFrame, selected_numeric: list[str]) -> tuple:
    train, test = split(df)
    baseline = fit(train, NUMERIC)
    final = fit(train, selected_numeric)
    now = datetime.now(timezone.utc)
    metrics = {
        "model_version": now.strftime("v%Y%m%dT%H%M%SZ"),
        "trained_at": now.isoformat(timespec="seconds"),
        "model_type": "Pipeline(scale + one-hot, balanced LogisticRegression)",
        "snapshot_date": str(df["snapshot_date"].iloc[0]),
        "train_rows": len(train),
        "test_rows": len(test),
        "test_churn_rate": round(float(test[TARGET].mean()), 4),
        "features": list(final.feature_names_in_),
        "baseline_all_12_features": evaluate(baseline, test),
        "final_model": evaluate(final, test),
    }
    logger.info("Baseline (12 features) test: %s", metrics["baseline_all_12_features"])
    logger.info("Final %s test: %s", metrics["features"], metrics["final_model"])
    return final, metrics


def run() -> dict:
    if not SELECTION_PATH.exists():
        raise FileNotFoundError(
            f"{SELECTION_PATH} missing; run src.pipelines.training.feature_selection"
        )
    selection = json.loads(SELECTION_PATH.read_text(encoding="utf-8"))
    pipeline, metrics = train_and_evaluate(load_gold(), selection["selected_numeric"])
    save_artifacts(pipeline, metrics)
    return metrics


if __name__ == "__main__":
    configure_logging()
    run()
