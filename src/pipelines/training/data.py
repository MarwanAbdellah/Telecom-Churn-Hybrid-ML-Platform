"""Load Gold features from PostgreSQL and split them once, reproducibly."""

import pandas as pd
from sklearn.model_selection import train_test_split

from src.core.config import RANDOM_STATE, TARGET, TEST_SIZE
from src.core.db import get_engine
from src.core.logging_config import get_logger
from src.warehouse.analytics import GOLD_TABLE, gold_features

logger = get_logger(__name__)


def load_gold(engine=None) -> pd.DataFrame:
    df = gold_features(engine or get_engine())
    logger.info("Loaded %d rows from %s", len(df), GOLD_TABLE)
    return df


def split(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Stratified train/test split. Same seed everywhere, so feature selection
    (train only) and final evaluation (test) always see the same rows."""
    train, test = train_test_split(
        df, test_size=TEST_SIZE, random_state=RANDOM_STATE, stratify=df[TARGET]
    )
    logger.info(
        "Split: %d train / %d test rows (seed %d)", len(train), len(test), RANDOM_STATE
    )
    return train, test
