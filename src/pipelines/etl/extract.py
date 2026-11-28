"""Extract: source CSVs -> Bronze (the original files, byte for byte)."""

import shutil

from src.core.config import BRONZE_DIR, SOURCE_DIR
from src.core.logging_config import get_logger

logger = get_logger(__name__)


def extract() -> int:
    files = sorted(SOURCE_DIR.glob("*.csv"))
    if not files:
        raise FileNotFoundError(f"no CSV files in {SOURCE_DIR}")
    BRONZE_DIR.mkdir(parents=True, exist_ok=True)
    for path in files:
        shutil.copy2(path, BRONZE_DIR / path.name)
    logger.info("Extract: copied %d source files to %s", len(files), BRONZE_DIR)
    return len(files)
