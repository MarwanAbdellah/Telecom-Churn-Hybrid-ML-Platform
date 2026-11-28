"""Compare Filter / Wrapper / Embedded selection on the numeric features.

    python -m src.pipelines.training.feature_selection

Uses ONLY the training split: each method is scored with stratified 5-fold
cross-validation (the selector is refitted inside every fold), so the test set
stays untouched until src/pipelines/training/train.py evaluates the final model once.
"""

import json

import pandas as pd
from sklearn.feature_selection import RFE, SelectFromModel, SelectKBest, f_classif
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

from src.core.config import NUMERIC, RANDOM_STATE, SELECTION_PATH, TARGET
from src.core.logging_config import configure_logging, get_logger
from src.pipelines.training.data import load_gold, split

logger = get_logger(__name__)

K = 5  # features kept by the Filter and Wrapper methods


def _classifier() -> LogisticRegression:
    return LogisticRegression(class_weight="balanced", max_iter=1000)


def selectors() -> dict:
    return {
        "filter": SelectKBest(f_classif, k=K),
        "wrapper": RFE(_classifier(), n_features_to_select=K),
        "embedded": SelectFromModel(
            LogisticRegression(
                l1_ratio=1, C=0.01, solver="liblinear", class_weight="balanced"
            )
        ),
    }


def _pipeline(selector=None) -> Pipeline:
    steps = [("scale", StandardScaler())]
    if selector is not None:
        steps.append(("select", selector))
    return Pipeline(steps + [("model", _classifier())])


def compare(train: pd.DataFrame, cv_folds: int = 5) -> dict:
    X, y = train[NUMERIC], train[TARGET]
    cv = StratifiedKFold(cv_folds, shuffle=True, random_state=RANDOM_STATE)
    results = {}
    candidates = {"all_numeric": None, **selectors()}
    for name, selector in candidates.items():
        scores = cross_val_score(_pipeline(selector), X, y, cv=cv, scoring="roc_auc")
        if selector is None:
            chosen = list(NUMERIC)
        else:
            # final feature list: same selector fitted once on the whole train split
            fitted = Pipeline([("scale", StandardScaler()), ("select", selector)])
            fitted.fit(X, y)
            chosen = [
                f for f, keep in zip(NUMERIC, fitted["select"].get_support()) if keep
            ]
        logger.info(
            "%s: CV ROC-AUC %.4f, %d features", name, scores.mean(), len(chosen)
        )
        results[name] = {
            "cv_roc_auc_mean": round(float(scores.mean()), 4),
            "cv_roc_auc_std": round(float(scores.std()), 4),
            "selected": chosen,
        }
    # best CV score among the three methods; fewer features breaks ties
    best = max(
        selectors(),
        key=lambda m: (results[m]["cv_roc_auc_mean"], -len(results[m]["selected"])),
    )
    return {
        "evaluated_on": f"training split only, {cv_folds}-fold stratified CV",
        "metric": "roc_auc",
        "train_rows": len(train),
        "methods": results,
        "best_method": best,
        "selected_numeric": results[best]["selected"],
    }


def run() -> dict:
    train, _ = split(load_gold())
    summary = compare(train)
    SELECTION_PATH.parent.mkdir(parents=True, exist_ok=True)
    SELECTION_PATH.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    logger.info(
        "Best method %s -> %s (saved %s)",
        summary["best_method"],
        summary["selected_numeric"],
        SELECTION_PATH,
    )
    return summary


if __name__ == "__main__":
    configure_logging()
    run()
