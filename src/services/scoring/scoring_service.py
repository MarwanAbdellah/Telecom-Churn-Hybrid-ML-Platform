"""One hybrid scoring pass: Gold + live-event aggregates + saved model.

The first pass (or a new model version) scores every Gold customer; later
passes only re-score customers with live events newer than their stored score.
Features come from features.py; reads/writes go through src/warehouse/serving.py.
"""

from src.core.logging_config import get_logger
from src.core.model_service import load_model, predict_frame, risk_level
from src.services.scoring.features import load_features
from src.warehouse.serving import scoring_state, upsert_predictions

logger = get_logger(__name__)


def score_once(engine, full: bool = False) -> int:
    """Score whoever needs it and upsert the results; returns rows written."""
    _, version = load_model()
    scored_at, stored, stale = scoring_state(engine, version)
    full = full or stored == 0
    if not full and not stale:
        logger.debug("No new live events; nothing to score")
        return 0

    df = load_features(engine, None if full else stale)
    probabilities = predict_frame(df)
    rows = [
        {
            "customer_id": int(cid),
            "churn_probability": round(float(p), 4),
            "risk_level": risk_level(p),
            "model_version": version,
            "scored_at": scored_at,
        }
        for cid, p in zip(df["customer_id"], probabilities)
    ]
    upsert_predictions(engine, rows)
    logger.info(
        "Scored %d customers (%s, model %s)",
        len(rows),
        "full" if full else "live update",
        version,
    )
    return len(rows)
