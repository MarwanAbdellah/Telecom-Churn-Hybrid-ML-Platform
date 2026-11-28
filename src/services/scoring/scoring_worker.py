"""Scoring worker: run scoring_service.score_once() forever, or once.

    python -m src.services.scoring.scoring_worker          # loop (SCORING_INTERVAL)
    python -m src.services.scoring.scoring_worker --once   # one pass, then exit

This file only decides when to score and how to survive failures; what a
scoring pass does lives in scoring_service.py.
"""

import argparse
import time

from src.core.config import SCORING_INTERVAL
from src.core.db import get_engine
from src.core.logging_config import configure_logging, get_logger
from src.services.scoring.scoring_service import score_once

logger = get_logger(__name__)


def main() -> None:
    configure_logging()
    parser = argparse.ArgumentParser(description="Hybrid churn scoring worker")
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--full", action="store_true", help="re-score everyone")
    args = parser.parse_args()
    engine = get_engine()
    while True:
        try:
            score_once(engine, full=args.full)
        except FileNotFoundError as error:  # model not trained yet: wait for it
            logger.warning("%s", error)
        except Exception:  # keep the long-running worker alive; retry next pass
            if args.once:
                raise
            logger.exception("Scoring pass failed")
        if args.once:
            break
        args.full = False
        time.sleep(SCORING_INTERVAL)


if __name__ == "__main__":
    main()
