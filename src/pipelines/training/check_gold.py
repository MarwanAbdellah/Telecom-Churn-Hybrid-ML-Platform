"""Fail fast if the Gold table is not usable training input.

python -m src.pipelines.training.check_gold
"""

import pandas as pd

from src.core.config import FEATURES, TARGET
from src.core.logging_config import configure_logging, get_logger
from src.pipelines.training.data import load_gold

logger = get_logger(__name__)


def check_gold(df: pd.DataFrame) -> dict:
    problems = []
    missing = [
        c for c in ["customer_id", "snapshot_date", *FEATURES, TARGET] if c not in df
    ]
    if missing:
        raise ValueError(f"Gold is missing columns: {missing}")
    if df.empty:
        problems.append("Gold table is empty")
    if not df["customer_id"].is_unique:
        problems.append("customer_id is not unique")
    if df["snapshot_date"].nunique() != 1:
        problems.append("expected exactly one snapshot_date")
    nulls = df[FEATURES + [TARGET]].isna().sum()
    if nulls.any():
        problems.append(f"null values: {nulls[nulls > 0].to_dict()}")
    if set(df[TARGET].unique()) != {0, 1}:
        problems.append(f"{TARGET} must contain both 0 and 1")
    if problems:
        logger.error("Gold check failed: %s", problems)
        raise ValueError("Gold check failed: " + "; ".join(problems))
    summary = {
        "rows": len(df),
        "snapshot_date": str(df["snapshot_date"].iloc[0]),
        "churn_rate": round(float(df[TARGET].mean()), 4),
    }
    logger.info("Gold check passed: %s", summary)
    return summary


if __name__ == "__main__":
    configure_logging()
    check_gold(load_gold())
